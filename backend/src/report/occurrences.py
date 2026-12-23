"""Expected vs done occurrences (I-02.04, plans/02): how often an action was due in a period and how many of those
occurrences were checked in as done or skipped.

All dates are the user's local calendar days (actions store local wall-clock times, check-ins store
`occurrence_date` as "YYYY-MM-DD"), so daylight-saving changes can't move an occurrence to another day.
"""
import datetime as dt
from collections import defaultdict

from util.date_util import is_paused, matches_recurrence

# Mongo projection of everything `occurrences` reads
SCHEDULE_FIELDS = {"repeat": 1, "repeat_rule": 1, "start_date": 1, "end_date": 1, "duration_minutes": 1, "pauses": 1,
                   "weekdays": 1}


def _day(value):
    if value is None:
        return None
    if isinstance(value, dt.datetime):
        return value.date()
    if isinstance(value, dt.date):
        return value
    return dt.date.fromisoformat(str(value)[:10])


def occurrences(action, start, end):
    """Sorted local dates in [start, end] (inclusive) on which `action` is due, without paused days. Unknown rules → no occurrences."""
    first = _day(action.get("start_date"))
    if first is None or end < start:
        return []
    if not action.get("repeat"):
        return [first] if start <= first <= end and not is_paused(action, first) else []
    rule = action.get("repeat_rule")
    if not rule:
        return []
    last = _day(action.get("end_date"))
    lo = max(start, first)
    hi = min(end, last) if last else end
    days = []
    day = lo
    try:
        while day <= hi:
            if matches_recurrence(first, last, rule, day, action.get("weekdays")) and not is_paused(action, day):
                days.append(day)
            day += dt.timedelta(days=1)
    except ValueError:
        return []
    return days


def _empty():
    return {"expected": 0, "done": 0, "skipped": 0}


def aggregate(actions, logs, start, end):
    """Counts per action, goal and value (plus a total) for [start, end].

    Only check-ins on an expected occurrence inside the period count; `done + skipped <= expected` always holds.
    Returns {"actions": {id: counts}, "goals": {id: counts}, "values": {id: counts}, "total": counts}.
    """
    by_action = defaultdict(dict)
    for log in logs:
        by_action[log["action_id"]][_day(log["occurrence_date"])] = log.get("status")
    result = {"actions": {}, "goals": defaultdict(_empty), "values": defaultdict(_empty), "total": _empty()}
    for action in actions:
        days = set(occurrences(action, start, end))
        statuses = [status for day, status in by_action.get(action["_id"], {}).items() if day in days]
        counts = {"expected": len(days), "done": statuses.count("done"), "skipped": statuses.count("skipped")}
        result["actions"][action["_id"]] = counts
        for bucket in (result["goals"][action.get("goal_id")], result["values"][action.get("value_id")], result["total"]):
            for key, n in counts.items():
                bucket[key] += n
    result["goals"], result["values"] = dict(result["goals"]), dict(result["values"])
    return result
