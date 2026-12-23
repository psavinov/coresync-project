"""Goals counted in numbers (I-04.33): `goals.measure {unit, min, mid, max}`.

Every done check-in adds its action's `progress_amount` (copied to the log as `amount`, so changing the action later
doesn't rewrite what was done). A goal's total is the sum over its own actions' check-ins; the level it has reached
follows from the total and is never stored (`goals.reached` stays the hand-ticked level of goals without a measure).
"""
LEVELS = ("min", "mid", "max")
DEFAULT_AMOUNT = 1


def level_set(goal, level):
    """Whether a goal says what `level` means: in words or as a number."""
    return bool(goal.get(level) or (goal.get("measure") or {}).get(level))


def reached(measure, total):
    """The highest level whose number `total` has reached, or None."""
    done = [level for level in LEVELS if measure.get(level) and total >= measure[level]]
    return done[-1] if done else None


def progress(db, user_id, goals):
    """{goal_id: {total, reached}} for the measured ones among `goals`; check-ins without an amount count 1."""
    measured = {g["_id"]: g["measure"] for g in goals if g.get("measure")}
    if not measured:
        return {}
    totals = {row["_id"]: row["total"] for row in db.action_logs.aggregate([
        {"$match": {"user_id": user_id, "goal_id": {"$in": list(measured)}, "status": "done"}},
        {"$group": {"_id": "$goal_id", "total": {"$sum": {"$ifNull": ["$amount", DEFAULT_AMOUNT]}}}},
    ])}
    out = {}
    for goal_id, measure in measured.items():
        total = round(totals.get(goal_id, 0), 2)
        out[goal_id] = {"total": total, "reached": reached(measure, total)}
    return out
