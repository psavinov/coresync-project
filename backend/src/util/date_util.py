"""Which actions are due "today" (BE-10, BE-11).

Dates are the user's local wall-clock dates (see util/time_util.py); callers
pass the user's `today`. The end date is inclusive and may be absent
(open-ended recurrence).
"""
import calendar
import datetime

from db.model.types import MAX_DURATION_MINUTES, REPEAT_RULES, normalize_repeat_rule


def _today(today):
    return today or datetime.date.today()


def _clamp_day(year, month, day):
    return min(day, calendar.monthrange(year, month)[1])


def _monday(day):
    return day - datetime.timedelta(days=day.weekday())


def matches_recurrence(start, end, rule, today, weekdays=None):
    """`start`/`end`/`today` are dates; `rule` is a canonical or aliased rule name. `weekdays` (0 = Monday): the days of
    a weekly or bi-weekly rule instead of the start's weekday; every other week counts from the Monday of the start's week."""
    rule = normalize_repeat_rule(rule)
    if rule not in REPEAT_RULES:
        raise ValueError(f"Invalid recurrence rule: {rule!r}")
    if today < start or (end is not None and today > end):
        return False

    days = (today - start).days
    if rule == "daily":
        return True
    if weekdays and rule in ("weekly", "bi-weekly"):
        weeks = (_monday(today) - _monday(start)).days // 7
        return today.weekday() in weekdays and (rule == "weekly" or weeks % 2 == 0)
    if rule == "weekly":
        return days % 7 == 0
    if rule == "bi-weekly":
        return days % 14 == 0
    if rule == "monthly":
        # Jan 31 -> Feb 28/29, Apr 30, ...
        return today.day == _clamp_day(today.year, today.month, start.day)
    # yearly: Feb 29 -> Feb 28 in non-leap years
    return today.month == start.month and today.day == _clamp_day(today.year, start.month, start.day)


def is_current_date_matching(start_date, today=None):
    return start_date.date() == _today(today)


def is_current_date_matching_recurrence(action, today=None):
    if not action.get("repeat_rule"):
        return False
    end = action.get("end_date")
    return matches_recurrence(action["start_date"].date(), end.date() if end else None,
                              action["repeat_rule"], _today(today), action.get("weekdays"))


def is_paused(action, day):
    """True when the local date `day` lies in one of the action's pauses (db.model.action.Pause)."""
    day = day.isoformat()
    return any(p["from"] <= day and (not p.get("until") or day < p["until"]) for p in action.get("pauses") or [])


def action_minutes(action):
    """How long the action takes, in minutes, or None when it wasn't said. Actions saved by a client older than
    I-04.28 have no `duration_minutes`: theirs is the time of day of `end_date` minus that of `start_date`."""
    if action.get("duration_minutes"):
        return action["duration_minutes"]
    start, end = action.get("start_date"), action.get("end_date")
    if not isinstance(start, datetime.datetime) or not isinstance(end, datetime.datetime):
        return None
    if action.get("repeat"):
        end = datetime.datetime.combine(start.date(), end.time())
    minutes = int((end - start).total_seconds() // 60)
    return minutes if 0 < minutes <= MAX_DURATION_MINUTES else None


def is_action_due(action, today=None):
    """True if the action should be shown on `today`. Raises ValueError for unknown rules."""
    if not action.get("start_date") or is_paused(action, _today(today)):
        return False
    if not action.get("repeat"):
        return is_current_date_matching(action["start_date"], today)
    return is_current_date_matching_recurrence(action, today)
