"""What-if (RP-04): the score after a few hypothetical changes, and the best moves. Nothing here writes anything.

A change only touches importance (value weights) or the planned part of effort (actions added or removed), never the
check-ins already done. So `Base` computes the done effort and each action's planned contribution once, and
`simulate()` re-adds the planned side through the engine's own functions (importance_shares, effort_shares,
alignment_score, value_status, with_points). `test_report_whatif.py` checks it equals a full `engine.compute()` on
the edited inputs.

Change vocabulary (closed): set_value_weight {value_id, weight 1–5} · add_weekly_action {value_id} (a weekly action
from today under the value's most important open goal, or without a goal when there is none) · pause_action {action_id} (no more occurrences from today;
its past check-ins still count).
"""
import datetime as dt

from report import engine, rules
from report.occurrences import aggregate, occurrences

CHANGE_TYPES = ("set_value_weight", "add_weekly_action", "pause_action")
WEIGHTS = range(1, 6)


class Base:
    """The user's inputs for `today` with the parts a change can't move computed once."""

    def __init__(self, values, goals, actions, logs, today):
        self.values, self.goals, self.actions, self.today = values, goals, actions, today
        self.open_goals = {g["_id"]: g for g in goals if not g.get("achieved")}
        end = today + dt.timedelta(days=rules.PLANNED_WINDOW_DAYS - 1)
        self.window = (today, end)
        counted = engine.counted_actions(actions, self.open_goals)
        per_action = aggregate(counted, logs, today, end)["actions"]
        self.contribution = {a["_id"]: (a.get("value_id"), per_action[a["_id"]]["expected"]
                                        * engine.occurrence_effort(a, self.open_goals.get(a.get("goal_id")))) for a in counted}
        self.done = engine.weighted_effort(values, goals, actions, logs,
                                           today - dt.timedelta(days=rules.DONE_WINDOW_DAYS - 1), today, "done")
        self.current = self.simulate([])

    def goal_for(self, value_id):
        """The value's most important open goal (ties: oldest id), or None."""
        goals = [g for g in self.open_goals.values() if g.get("value_id") == value_id]
        return min(goals, key=lambda g: (-g.get("weight", rules.GOAL_WEIGHT_NEUTRAL), g["_id"]), default=None)

    def weekly_action(self, value_id, n=0):
        goal = self.goal_for(value_id) or {}
        return {"_id": f"whatif-{value_id}-{n}", "goal_id": goal.get("_id"), "value_id": value_id, "repeat": True,
                "repeat_rule": "weekly", "start_date": dt.datetime.combine(self.today, dt.time()), "end_date": None}

    def simulate(self, changes):
        """{alignment, by_value} after `changes` (already validated). Unknown ids are ignored."""
        weights = {v["_id"]: v.get("weight", 0) for v in self.values}
        planned = {v["_id"]: 0.0 for v in self.values}
        paused = {c["action_id"] for c in changes if c["type"] == "pause_action"}
        for aid, (vid, amount) in self.contribution.items():
            if vid in planned and aid not in paused:
                planned[vid] += amount
        added = []
        for n, change in enumerate(changes):
            if change["type"] == "set_value_weight" and change["value_id"] in weights:
                weights[change["value_id"]] = change["weight"]
            elif change["type"] == "add_weekly_action" and change["value_id"] in planned:
                action = self.weekly_action(change["value_id"], n)
                added.append(action)
                planned[change["value_id"]] += len(occurrences(action, *self.window)) \
                    * engine.occurrence_effort(action, self.open_goals.get(action["goal_id"]))
        values = [{**v, "weight": weights[v["_id"]]} for v in self.values]
        importance, _ = engine.importance_shares(values)
        effort, _ = engine.effort_shares(values, self.goals, planned, self.done)
        with_plan = engine.planned_values(self.goals, self.actions + added)
        by_value = {vid: {"importance": importance[vid], "effort": effort[vid],
                          "status": engine.value_status(importance[vid], effort[vid], vid in with_plan)}
                    for vid in importance}
        return {"alignment": engine.alignment_score(importance, effort), "by_value": engine.with_points(by_value)}


def moves(base):
    """Up to TOP_MOVES changes that raise the score most, one per value, each by at least MIN_MOVE_GAIN points:
    plan one more weekly action for an under-invested value, or pause the biggest recurring action of an
    over-invested one. [{code, value_id, goal_id, action_id?, title?, from, to}]"""
    current = base.current["alignment"]
    if current is None:
        return []
    candidates = []
    for value in base.values:
        vid = value["_id"]
        status = base.current["by_value"][vid]["status"]
        if status == engine.STATUS_UNDER:
            change = {"type": "add_weekly_action", "value_id": vid}
            move = {"code": "MOVE_ADD_WEEKLY_ACTION", "value_id": vid, "goal_id": (base.goal_for(vid) or {}).get("_id")}
        elif status == engine.STATUS_OVER:
            mine = [(amount, aid) for aid, (v, amount) in base.contribution.items() if v == vid and amount]
            recurring = {a["_id"]: a for a in base.actions if a.get("repeat")}
            mine = [(amount, aid) for amount, aid in mine if aid in recurring]
            if not mine:
                continue
            _, aid = max(mine, key=lambda m: (m[0], m[1]))
            change = {"type": "pause_action", "action_id": aid}
            move = {"code": "MOVE_PAUSE_ACTION", "value_id": vid, "goal_id": recurring[aid].get("goal_id"),
                    "action_id": aid, "title": recurring[aid].get("summary")}
        else:
            continue
        after = base.simulate([change])["alignment"]
        if after is not None and after - current >= rules.MIN_MOVE_GAIN:
            candidates.append({**move, "from": current, "to": after, "_weight": value.get("weight", 0)})
    candidates.sort(key=lambda m: (-(m["to"] - m["from"]), -m["_weight"], m["value_id"]))
    return [{k: v for k, v in m.items() if k != "_weight"} for m in candidates[:rules.TOP_MOVES]]


def validate(changes, value_ids, action_ids):
    """(changes, None) or (None, [field errors]) for a simulate request body's `changes`."""
    if not isinstance(changes, list) or len(changes) > rules.MAX_SIMULATED_CHANGES:
        return None, [{"field": "changes", "rule": "max_items", "params": {"max": rules.MAX_SIMULATED_CHANGES}}]
    clean = []
    for i, change in enumerate(changes):
        field = f"changes[{i}]"
        kind = change.get("type") if isinstance(change, dict) else None
        if kind not in CHANGE_TYPES:
            return None, [{"field": f"{field}.type", "rule": "one_of", "params": {"values": list(CHANGE_TYPES)}}]
        if kind == "pause_action":
            if change.get("action_id") not in action_ids:
                return None, [{"field": f"{field}.action_id", "rule": "unknown"}]
            clean.append({"type": kind, "action_id": change["action_id"]})
            continue
        if change.get("value_id") not in value_ids:
            return None, [{"field": f"{field}.value_id", "rule": "unknown"}]
        if kind == "set_value_weight":
            weight = change.get("weight")
            if isinstance(weight, bool) or not isinstance(weight, int) or weight not in WEIGHTS:
                return None, [{"field": f"{field}.weight", "rule": "range", "params": {"min": 1, "max": 5}}]
            clean.append({"type": kind, "value_id": change["value_id"], "weight": weight})
        else:
            clean.append({"type": kind, "value_id": change["value_id"]})
    return clean, None
