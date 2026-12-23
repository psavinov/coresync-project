"""Best times (I-16.13): when each action really gets done, from the user's own check-ins. Pure functions.

    observed(action, logs, tz, today)   minutes after local midnight of the action's same-day "done" check-ins
    best_time(action, logs, tz, today)  {"from", "to", "median", "iqr", "done"} when a different time is clearly
                                        better, else None
    weekday_hint(action, rhythm)        {"from", "to"} weekdays (0 = Monday) for a weekly / bi-weekly action planned on
                                        the user's weakest weekday while another one is clearly better, else None

A check-in's time is when it was last marked done (`updated_at`, naive UTC, converted to the user's timezone). Only
check-ins made on the occurrence's own local day count: logging yesterday's walk this morning says nothing about
when the walk happened. A bell "Done" right after a reminder records the reminder time: the drafts say "you usually
check in around", not "you usually do it at".

No raw timestamps leave this module, only aggregates. Coaching thresholds live here, not in `report/rules.py`: they
don't move the score.
"""
import datetime as dt
import statistics

from report.occurrences import _day
from util.time_util import UTC

ROUND_TO = 15                    # minutes
WINDOW_DAYS = 56                 # check-ins of the last 8 weeks
MIN_CHECKINS = 6                 # same-day "done" check-ins needed before a new time is suggested
MAX_IQR_MINUTES = 120            # the middle half of those check-ins must lie within 2 hours (a habit time exists)
MIN_SHIFT_MINUTES = 45           # and be at least this far from the planned time
MIN_WEEKDAY_GAP = 0.3            # best weekday's done rate minus the weakest one's, for a weekday hint


def _local(ts, tz):
    if not isinstance(ts, dt.datetime):
        return None
    aware = ts if ts.tzinfo else ts.replace(tzinfo=UTC)
    return aware.astimezone(tz)


def scheduled_minutes(action):
    """Minutes after midnight of the action's planned time, or None without a time of day."""
    start = action.get("start_date")
    if isinstance(start, str):
        try:
            start = dt.datetime.fromisoformat(start)
        except ValueError:
            return None
    if not isinstance(start, dt.datetime):
        return None
    minutes = start.hour * 60 + start.minute
    return minutes or None                  # 00:00 is a date without a time of day


def observed(action, logs, tz, today, days=None):
    """Sorted minutes-of-day of same-day "done" check-ins in the last `days` (default WINDOW_DAYS)."""
    since = today - dt.timedelta(days=(days or WINDOW_DAYS) - 1)
    found = []
    for log in logs:
        if log.get("action_id") != action["_id"] or log.get("status") != "done":
            continue
        day = _day(log.get("occurrence_date"))
        if day is None or not since <= day <= today:
            continue
        local = _local(log.get("updated_at") or log.get("created_at"), tz)
        if local is None or local.date() != day:
            continue
        found.append(local.hour * 60 + local.minute)
    return sorted(found)


def _quartiles(minutes):
    if len(minutes) < 4:
        return minutes[0], minutes[-1]
    q = statistics.quantiles(minutes, n=4, method="inclusive")
    return q[0], q[2]


def hhmm(minutes):
    minutes = int(minutes) % (24 * 60)
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def best_time(action, logs, tz, today):
    planned = scheduled_minutes(action)
    if planned is None:
        return None
    times = observed(action, logs, tz, today)
    if len(times) < MIN_CHECKINS:
        return None
    median = statistics.median(times)
    low, high = _quartiles(times)
    if high - low > MAX_IQR_MINUTES:
        return None                                   # no habit time yet: nothing to suggest
    target = int(round(median / ROUND_TO) * ROUND_TO) % (24 * 60)
    if abs(target - planned) < MIN_SHIFT_MINUTES:
        return None
    return {"from": hhmm(planned), "to": hhmm(target), "median": hhmm(median), "iqr": int(high - low),
            "done": len(times)}


def weekday_hint(action, rhythm):
    """The user's weekday pattern says another day suits a weekly action better (advice only: changing an action's
    weekday rewrites its past occurrences, so the user does it in the editor)."""
    if not action.get("repeat") or action.get("repeat_rule") not in ("weekly", "bi-weekly"):
        return None
    first = _day(action.get("start_date"))
    weak, best = (rhythm or {}).get("weak_weekday"), (rhythm or {}).get("best_weekday")
    if first is None or weak is None or best is None or (action.get("weekdays") or [first.weekday()]) != [weak]:
        return None
    rows = rhythm["by_weekday"]
    rate = {wd: rows[wd]["done"] / rows[wd]["expected"] for wd in (weak, best) if rows[wd]["expected"]}
    if len(rate) < 2 or rate[best] - rate[weak] < MIN_WEEKDAY_GAP:
        return None
    return {"from": weak, "to": best, "from_rate": round(100 * rate[weak]), "to_rate": round(100 * rate[best])}
