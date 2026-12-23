"""Report insights v2 (I-02.07, plans/02 §2.3 "Actionability"): stable codes the frontend translates, each with
`{code, severity, entity_ids, params, priority}`. priority = severity × the importance of the values involved.
Problems are ranked (top 3 go to the summary); wins are positive and listed separately.

Codes: VALUES_WITHOUT_GOALS · GOALS_WITHOUT_TARGETS · GOALS_OVERDUE · GOALS_NO_ACTIONS · GOALS_STALE ·
GOALS_DUE_SOON · ACTION_NEVER_DONE (RP-03) · FOCUS (merges the three old priority warnings and "too many ongoing goals") · WINS.
"""
import datetime as dt

from report import rules
from report.engine import planned_values
from report.occurrences import _day
from report.rhythm import never_done
from util.date_util import is_paused
from util.goal_measure import level_set

TARGET_LEVELS = ("min", "mid", "max")


def _insight(code, entity_ids, importance, **params):
    severity = rules.SEVERITY[code]
    return {"code": code, "severity": severity, "entity_ids": sorted(entity_ids), "params": params,
            "priority": severity * importance}


def _max_weight(value_ids, weights):
    return max((weights.get(v, 0) for v in value_ids), default=0)


def build(values, goals, actions, logs, today):
    """{"problems": [...ranked], "top": [...first TOP_INSIGHTS], "wins": [...]} for the user's local `today`."""
    weights = {v["_id"]: v.get("weight", 0) for v in values}
    open_goals = [g for g in goals if not g.get("achieved") and g.get("value_id") in weights]
    value_of = {g["_id"]: g.get("value_id") for g in goals}
    problems = []

    with_plan = planned_values(goals, actions)          # I-04.32: everyday actions are a plan too
    no_goals = [v["_id"] for v in values if v["_id"] not in with_plan]
    if no_goals:
        problems.append(_insight("VALUES_WITHOUT_GOALS", no_goals, _max_weight(no_goals, weights), count=len(no_goals)))

    missing = {g["_id"]: [lvl for lvl in TARGET_LEVELS if not level_set(g, lvl)] for g in open_goals}
    missing = {gid: levels for gid, levels in missing.items() if len(levels) == len(TARGET_LEVELS)}   # I-02.27: none at all
    if missing:
        problems.append(_insight("GOALS_WITHOUT_TARGETS", missing, _max_weight({value_of[g] for g in missing}, weights),
                                 count=len(missing), missing=missing))

    overdue = [g["_id"] for g in open_goals if g.get("deadline") and _day(g["deadline"]) < today]
    if overdue:
        problems.append(_insight("GOALS_OVERDUE", overdue, _max_weight({value_of[g] for g in overdue}, weights),
                                 count=len(overdue)))

    soon_end = today + dt.timedelta(days=rules.DUE_SOON_DAYS)
    due_soon = [g["_id"] for g in open_goals if g.get("deadline") and today <= _day(g["deadline"]) <= soon_end]
    if due_soon:
        problems.append(_insight("GOALS_DUE_SOON", due_soon, _max_weight({value_of[g] for g in due_soon}, weights),
                                 count=len(due_soon), days=rules.DUE_SOON_DAYS))

    with_actions = {a.get("goal_id") for a in actions}
    no_actions = [g["_id"] for g in open_goals if g["_id"] not in with_actions]
    if no_actions:
        problems.append(_insight("GOALS_NO_ACTIONS", no_actions, _max_weight({value_of[g] for g in no_actions}, weights),
                                 count=len(no_actions)))

    stale_before = today - dt.timedelta(days=rules.STALE_AFTER_DAYS)
    goal_of_action = {a["_id"]: a.get("goal_id") for a in actions}
    last_log = {}
    for log in logs:
        gid = goal_of_action.get(log["action_id"])
        if gid:
            last_log[gid] = max(last_log.get(gid, _day(log["occurrence_date"])), _day(log["occurrence_date"]))
    running = {a.get("goal_id") for a in actions if not is_paused(a, today)}      # I-04.30: a paused goal isn't stale
    stale = [g["_id"] for g in open_goals if g["_id"] in running
             and (_day(g.get("create_date")) or today) <= stale_before
             and last_log.get(g["_id"], stale_before) <= stale_before]
    if stale:
        problems.append(_insight("GOALS_STALE", stale, _max_weight({value_of[g] for g in stale}, weights),
                                 count=len(stale), days=rules.STALE_AFTER_DAYS))

    # RP-03: an action planned again and again but never done (follow-through window); one row per action
    running_goals = {g["_id"] for g in open_goals} | {None}
    never = [a for a in never_done(actions, logs, today) if a["value_id"] in weights and a["goal_id"] in running_goals]
    if never:
        first = min(never, key=lambda a: (-a["expected"], a["action_id"]))   # named in the sentence; the rest counted
        problems.append(_insight("ACTION_NEVER_DONE", [a["action_id"] for a in never],
                                 _max_weight({a["value_id"] for a in never}, weights), count=len(never), first=first,
                                 days=rules.FOLLOW_THROUGH_WINDOW_DAYS))

    focus = focus_insight(values, goals, weights)
    if focus:
        problems.append(focus)

    problems.sort(key=lambda i: (-i["priority"], -i["severity"], i["code"], i["entity_ids"]))
    won_after = today - dt.timedelta(days=rules.WINS_WINDOW_DAYS)
    achieved = [g["_id"] for g in goals if g.get("achieved") and (_day(g.get("last_modified_date")) or today) >= won_after]
    wins = [_insight("WINS", achieved, _max_weight({value_of[g] for g in achieved}, weights), count=len(achieved),
                     days=rules.WINS_WINDOW_DAYS)] if achieved else []
    return {"problems": problems, "top": problems[:rules.TOP_INSIGHTS], "wins": wins}


def focus_insight(values, goals, weights):
    """One FOCUS insight when importance is extreme (most goals high, most values or goals low) or a value has
    too many ongoing goals; None otherwise. `reasons` lists which extremes apply."""
    reasons = []
    graded = [g for g in goals if "weight" in g]
    if graded and sum(g["weight"] >= rules.HIGH_IMPORTANCE for g in graded) > len(graded) * rules.MANY_HIGH_PRIORITY_SHARE:
        reasons.append("many_high_priority_goals")
    if values and sum(v.get("weight", 0) <= rules.LOW_IMPORTANCE for v in values) > len(values) * rules.MANY_LOW_PRIORITY_SHARE:
        reasons.append("many_low_priority_values")
    if graded and sum(g["weight"] <= rules.LOW_IMPORTANCE for g in graded) > len(graded) * rules.MANY_LOW_PRIORITY_SHARE:
        reasons.append("many_low_priority_goals")
    crowded = [v["_id"] for v in values
               if sum(g.get("value_id") == v["_id"] and not g.get("deadline") for g in goals) > rules.TOO_MANY_ONGOING_GOALS]
    if crowded:
        reasons.append("too_many_ongoing_goals")
    if not reasons:
        return None
    distribution = {str(w): sum(g["weight"] == w for g in graded) for w in sorted({g["weight"] for g in graded})}
    return _insight("FOCUS", crowded, _max_weight(crowded, weights) or max(weights.values(), default=0),
                    reasons=reasons, goal_importance=distribution)


WHOLE_INSIGHT = "_"   # entity id for dismissing an insight that has no entities (e.g. FOCUS without crowded values)


def without_dismissed(result, dismissed):
    """`build()` output minus dismissed (code, entity_id) pairs (I-02.16). An insight loses the dismissed entities;
    it disappears when none are left (or when it was dismissed as a whole). `top` is recomputed."""
    def keep(insight):
        if (insight["code"], WHOLE_INSIGHT) in dismissed:
            return None
        ids = [eid for eid in insight["entity_ids"] if (insight["code"], eid) not in dismissed]
        if insight["entity_ids"] and not ids:
            return None
        if len(ids) == len(insight["entity_ids"]):
            return insight
        params = dict(insight["params"])
        if "count" in params:
            params["count"] = len(ids)
        if isinstance(params.get("missing"), dict):
            params["missing"] = {k: v for k, v in params["missing"].items() if k in ids}
        if isinstance(params.get("first"), dict) and params["first"].get("action_id") not in ids:
            params.pop("first")
        return {**insight, "entity_ids": ids, "params": params}

    problems = [i for i in (keep(i) for i in result["problems"]) if i]
    wins = [i for i in (keep(i) for i in result["wins"]) if i]
    return {"problems": problems, "top": problems[:rules.TOP_INSIGHTS], "wins": wins}
