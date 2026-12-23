"""Weekly recap (RP-05): a few cards built only from stored snapshots, so a recap reads the same a month later.

`build(snapshot, previous, history)`:
* `snapshot`: the full stored report (inputs included); `previous`: the visible one before it, or None;
* `history`: the user's visible snapshots up to this one, oldest first ({alignment, follow_through,
  algorithm_version}), for personal bests.

Cards, in order (one left out when it has nothing to say):
WEEK {alignment, delta, done, expected} · MOVER {value_id, title, delta} or {steady: True} · FOCUS {goals: [{goal_id,
title, achieved, done, expected, has_actions}], moved, total} · WINS {achieved: [titles], streak, best: score|
follow_through|None} · NEXT {insight}. A first recap (no previous) is WEEK and NEXT; after a
change of the calculation there is no delta and no MOVER.
"""
import datetime as dt

from report import compare, rhythm, rules
from report.occurrences import aggregate
from report.store import expand

WEEK = 7


def _today(snapshot):
    return dt.date.fromisoformat(snapshot["period"]["to"])


def _week_counts(actions, logs, today, goal_ids=None, start=None):
    chosen = [a for a in actions if goal_ids is None or a.get("goal_id") in goal_ids]
    total = aggregate(chosen, logs, start or today - dt.timedelta(days=WEEK - 1), today)["total"]
    return total["done"], total["expected"]


def _mover(previous, snapshot):
    by_value = compare.diff(previous, snapshot)["by_value"]
    moved = [(vid, row) for vid, row in by_value.items() if row.get("points") and row.get("after")]
    if not moved:
        return {"steady": True}
    vid, row = max(moved, key=lambda item: (abs(item[1]["points"]["delta"]), item[0]))
    gained = -row["points"]["delta"]                        # fewer points lost = points gained
    if abs(gained) < rules.RECAP_MOVER_MIN:
        return {"steady": True}
    return {"value_id": vid, "title": row.get("title"), "delta": round(gained)}


def _focus(snapshot, focus_from, actions, logs, today):
    """Last review's focus goals and what happened to them since that review."""
    ids = (focus_from.get("review") or {}).get("focus_goal_ids") or []
    if not ids:
        return None
    goals = {g["_id"]: g for g in snapshot["inputs"]["goals"]}
    start = dt.date.fromisoformat(focus_from["period"]["to"]) + dt.timedelta(days=1)
    rows = []
    for gid in ids:
        goal = goals.get(gid)
        if goal is None:                                    # deleted or archived since: skipped
            continue
        has_actions = any(a.get("goal_id") == gid for a in actions)
        done, expected = _week_counts(actions, logs, today, {gid}, start=min(start, today))
        rows.append({"goal_id": gid, "title": goal.get("title"), "achieved": bool(goal.get("achieved")),
                     "done": done, "expected": expected, "has_actions": has_actions})
    if not rows:
        return None
    return {"goals": rows, "moved": sum(1 for r in rows if r["achieved"] or r["done"]), "total": len(rows)}


def _best(snapshot, history):
    """A personal best on this snapshot: needs RECAP_BEST_MIN_SNAPSHOTS of the same algorithm before it."""
    same = [h for h in history if h.get("algorithm_version") == snapshot["algorithm_version"]][:-1]
    if len(same) < rules.RECAP_BEST_MIN_SNAPSHOTS:
        return None
    metrics = snapshot["metrics"]
    for key in ("alignment", "follow_through"):
        now = metrics.get(key)
        before = [h[key] for h in same if h.get(key) is not None]
        if now is not None and before and now > max(before):
            return key
    return None


def build(snapshot, previous=None, history=(), focus_from=None):
    """`focus_from`: the latest review snapshot before this one (its focus goals are "last week's focus")."""
    _, _, actions, logs = expand(snapshot["inputs"])
    today = _today(snapshot)
    metrics = snapshot["metrics"]
    done, expected = _week_counts(actions, logs, today)
    delta = None
    comparable = bool(previous) and previous.get("algorithm_version") == snapshot.get("algorithm_version")   # I-02.26
    if comparable and previous["metrics"].get("alignment") is not None and metrics.get("alignment") is not None:
        delta = metrics["alignment"] - previous["metrics"]["alignment"]
    cards = [{"code": "WEEK", "params": {"alignment": metrics.get("alignment"), "delta": delta,
                                         "done": done, "expected": expected}}]
    if previous:
        if comparable:
            cards.append({"code": "MOVER", "params": _mover(previous, snapshot)})
        focus = _focus(snapshot, focus_from, actions, logs, today) if focus_from else None
        if focus:
            cards.append({"code": "FOCUS", "params": focus})
        before = {g["_id"]: g for g in previous["inputs"]["goals"]}
        achieved = [g.get("title") for g in snapshot["inputs"]["goals"]
                    if g.get("achieved") and not (before.get(g["_id"]) or {}).get("achieved")]
        streak = rhythm.streak(logs, today)
        best = _best(snapshot, list(history))
        if achieved or streak >= rules.RECAP_STREAK_MIN or best:
            cards.append({"code": "WINS", "params": {"achieved": achieved, "streak": streak, "best": best}})
    top = (snapshot.get("insights") or {}).get("top") or []
    if top:
        cards.append({"code": "NEXT", "params": {"insight": top[0]}})
    return cards
