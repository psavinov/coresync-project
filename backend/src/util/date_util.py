"""Which actions are due "today" (BE-10, BE-11).

Dates are the user's local wall-clock dates (see util/time_util.py); callers
pass the user's `today`. The end date is inclusive and may be absent
(open-ended recurrence).
"""
import calendar
import datetime

from db.model.types import REPEAT_RULES, normalize_repeat_rule


def _today(today):
    return today or datetime.date.today()


def _clamp_day(year, month, day):
    return min(day, calendar.monthrange(year, month)[1])


def matches_recurrence(start, end, rule, today):
    """`start`/`end`/`today` are dates; `rule` is a canonical or aliased rule name."""
    rule = normalize_repeat_rule(rule)
    if rule not in REPEAT_RULES:
        raise ValueError(f"Invalid recurrence rule: {rule!r}")
    if today < start or (end is not None and today > end):
        return False

    days = (today - start).days
    if rule == "daily":
        return True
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
                              action["repeat_rule"], _today(today))


def is_action_due(action, today=None):
    """True if the action should be shown on `today`. Raises ValueError for unknown rules."""
    if not action.get("start_date"):
        return False
    if not action.get("repeat"):
        return is_current_date_matching(action["start_date"], today)
    return is_current_date_matching_recurrence(action, today)
