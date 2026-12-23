"""Report engine (I-02.06, plans/02 §2.3; by time since algorithm 3.0, I-02.26): pure functions from the user's plan and check-ins to metrics.

    Importance share   I_v = w_v / Σ w
    Planned effort     P_v = Σ minutes of the occurrences expected in the next 30 days × goal.weight / 3
    Done effort        D_v = Σ minutes of the occurrences done in the last 30 days × goal.weight / 3
                       (an action's duration, 30 when it has none, at most 240 per occurrence)
    Effort share       E_v = ¼·P_v/ΣP + ¾·D_v/ΣD   (no logs → P share; no plan → D share; neither → goals share)
    Alignment          A   = round(100 · (1 − ½ Σ |I_v − E_v|))
    Value status       none (no goals, no everyday actions) · aligned (|I − E| < band) · needs_attention (E < I) · over_invested (E > I)
    Follow-through     done / expected over the last 28 days
    Points lost        L_v = 100 · ½ · |I_v − E_v|, so Σ L_v = 100 − the unrounded A (RP-02)

Every number comes with the inputs it was computed from (`inputs`), for the "How is this calculated?" panel.
Windows, weights and thresholds come from `report.rules`. Achieved goals and their actions don't count as effort.
"""
import datetime as dt

from report import rules
from report.occurrences import aggregate
from util.date_util import action_minutes

STATUS_NONE, STATUS_ALIGNED, STATUS_UNDER, STATUS_OVER = "none", "aligned", "needs_attention", "over_invested"
MAX_GAP = 2   # Σ|I − E| of two share distributions is at most 2, so the gap / MAX_GAP is in [0, 1]


def _share(part, total):
    return part / total if total else 0.0


def importance_shares(values):
    total = sum(v.get("weight", 0) for v in values)
    return {v["_id"]: _share(v.get("weight", 0), total) for v in values}, total


def _goal_factor(goal):
    """How much a goal's importance scales its actions' effort; an action without a goal is neutral (I-04.32)."""
    if goal is None:
        return 1.0
    return goal.get("weight", rules.GOAL_WEIGHT_NEUTRAL) / rules.GOAL_WEIGHT_NEUTRAL


def occurrence_effort(action, goal):
    """What one occurrence of `action` counts: its minutes × the goal's factor."""
    minutes = min(action_minutes(action) or rules.EFFORT_DEFAULT_MINUTES, rules.EFFORT_MAX_MINUTES)
    return minutes * _goal_factor(goal)


def counted_actions(actions, open_goals):
    """The actions that count as effort: those of open goals, and everyday ones without a goal (I-04.32)."""
    return [a for a in actions if not a.get("goal_id") or a["goal_id"] in open_goals]


def planned_values(goals, actions):
    """Ids of the values with something under them: a goal or an everyday action."""
    return {g.get("value_id") for g in goals} | {a.get("value_id") for a in actions if not a.get("goal_id")}


def weighted_effort(values, goals, actions, logs, start, end, field):
    """Σ per value of the effort of its occurrences (`expected` or `done`) in [start, end]."""
    open_goals = {g["_id"]: g for g in goals if not g.get("achieved")}
    effort = {v["_id"]: 0.0 for v in values}
    counted = counted_actions(actions, open_goals)
    per_action = aggregate(counted, logs, start, end)["actions"]
    for action in counted:
        if action.get("value_id") in effort:
            effort[action["value_id"]] += per_action[action["_id"]][field] * occurrence_effort(action, open_goals.get(action.get("goal_id")))
    return effort


def effort_shares(values, goals, planned, done):
    """(E per value, basis). Basis says which formula applied: blend | planned | done | goals."""
    total_p, total_d = sum(planned.values()), sum(done.values())
    if total_p and total_d:
        weight = rules.PLANNED_WEIGHT
        return {v: weight * _share(planned[v], total_p) + (1 - weight) * _share(done[v], total_d) for v in planned}, "blend"
    if total_p:
        return {v: _share(planned[v], total_p) for v in planned}, "planned"
    if total_d:
        return {v: _share(done[v], total_d) for v in done}, "done"
    counts = {v["_id"]: sum(1 for g in goals if g.get("value_id") == v["_id"]) for v in values}
    return {v: _share(n, sum(counts.values())) for v, n in counts.items()}, "goals"


def value_status(importance, effort, has_plan):
    if not has_plan:
        return STATUS_NONE
    if abs(importance - effort) < rules.ALIGNED_BAND:
        return STATUS_ALIGNED
    return STATUS_UNDER if effort < importance else STATUS_OVER


def points_lost(importance, effort):
    """RP-02: what one value costs the score: 100 · ½ · |I − E|. Over all values these add up to 100 − the unrounded
    score, so the score can be shown as 100 minus the points each value costs."""
    if importance is None or effort is None:
        return 0.0
    return round(rules.SCORE_MAX * abs(importance - effort) / MAX_GAP, 4)


def direction(importance, effort):
    """`under` (less effort than importance) or `over`; None when they're equal."""
    if importance is None or effort is None or importance == effort:
        return None
    return "under" if effort < importance else "over"


def with_points(by_value):
    """`by_value` with `points_lost` and `direction` on every value (old snapshots get them from their shares)."""
    return {vid: {**m, "points_lost": points_lost(m.get("importance"), m.get("effort")),
                  "direction": direction(m.get("importance"), m.get("effort"))} for vid, m in (by_value or {}).items()}


def alignment_score(importance, effort):
    if not importance:
        return None
    gap = sum(abs(importance[v] - effort.get(v, 0.0)) for v in importance)
    return round(rules.SCORE_MAX * (1 - gap / MAX_GAP))


def follow_through(actions, logs, today):
    start = today - dt.timedelta(days=rules.FOLLOW_THROUGH_WINDOW_DAYS - 1)
    total = aggregate(actions, logs, start, today)["total"]
    rate = total["done"] / total["expected"] if total["expected"] else None
    return rate, {"from": start.isoformat(), "to": today.isoformat(), **total}


def compute(values, goals, actions, logs, today):
    """All v2 metrics for one user on `today` (their local date). Inputs are lists of plain dicts."""
    importance, total_weight = importance_shares(values)
    planned = weighted_effort(values, goals, actions, logs, today,
                              today + dt.timedelta(days=rules.PLANNED_WINDOW_DAYS - 1), "expected")
    done = weighted_effort(values, goals, actions, logs, today - dt.timedelta(days=rules.DONE_WINDOW_DAYS - 1),
                           today, "done")
    effort, basis = effort_shares(values, goals, planned, done)
    goal_counts = {v["_id"]: sum(1 for g in goals if g.get("value_id") == v["_id"]) for v in values}
    with_plan = planned_values(goals, actions)
    rate, ft_inputs = follow_through(actions, logs, today)

    by_value = {}
    for value in values:
        vid = value["_id"]
        by_value[vid] = {
            "importance": importance[vid], "effort": effort[vid],
            "status": value_status(importance[vid], effort[vid], vid in with_plan),
            "inputs": {"weight": value.get("weight", 0), "total_weight": total_weight,
                       "planned": planned[vid], "planned_total": sum(planned.values()),
                       "done": done[vid], "done_total": sum(done.values()),
                       "goals": goal_counts[vid], "goals_total": sum(goal_counts.values())},
        }
    return {
        "algorithm_version": rules.ALGORITHM_VERSION,
        "alignment": alignment_score(importance, effort),
        # RP-02: by_value carries points_lost / direction too (see with_points)
        "follow_through": rate,
        "effort_basis": basis,
        "by_value": with_points(by_value),
        "inputs": {"today": today.isoformat(), "follow_through": ft_inputs, "rules": rules.as_dict()},
    }
