"""Build the ICS document for one user's actions (I-15.08, RFC 5545).

Action `start_date`/`end_date` are the user's local wall-clock times (util/time_util), so events are written with
`TZID=<the user's zone>` plus a VTIMEZONE generated from zoneinfo (Outlook needs it; Apple and Google accept it).

* One-off action: one event of the action's duration (`action_minutes`; 30 min when it has none).
* Repeating action: one event with an RRULE; `end_date` is the last day (UNTIL), or missing (no end). Paused days are
  EXDATEs; a pause without an end ends the series the day before it, and a one-off on a paused day is left out.
  Rules match util/date_util.matches_recurrence, including its clamping: a monthly action on the 31st falls on the
  last day of shorter months (`BYMONTHDAY=28,29,30,31;BYSETPOS=-1`), a yearly one on Feb 29 on Feb 28.
* Weekly and bi-weekly actions on `weekdays` get BYDAY.
* Midnight start without a duration → all-day event.
* Archived actions and ones that ended more than `KEEP_PAST` ago are left out.
"""
import datetime as dt
import hashlib

from icalendar import Calendar, Event, Timezone, vRecur

from report.occurrences import occurrences
from util.date_util import action_minutes
from util.time_util import UTC

PRODID = "-//CoreSync//Calendar feed 1.0//EN"
DEFAULT_DURATION = dt.timedelta(minutes=30)
KEEP_PAST = dt.timedelta(days=90)
REFRESH = dt.timedelta(hours=1)
FREQ = {"daily": ("DAILY", 1), "weekly": ("WEEKLY", 1), "bi-weekly": ("WEEKLY", 2), "monthly": ("MONTHLY", 1),
        "yearly": ("YEARLY", 1)}
BYDAY = ("MO", "TU", "WE", "TH", "FR", "SA", "SU")


def rrule(action, tz, all_day):
    """The RRULE dict for a repeating action, or None for unknown rules."""
    rule = FREQ.get(action.get("repeat_rule") or "")
    if rule is None:
        return None
    freq, interval = rule
    recur = {"FREQ": freq}
    if interval > 1:
        recur["INTERVAL"] = interval
    if freq == "WEEKLY" and action.get("weekdays"):
        recur["BYDAY"] = [BYDAY[day] for day in action["weekdays"]]
    start = action["start_date"]
    if freq == "MONTHLY" and start.day > 28:
        recur["BYMONTHDAY"] = list(range(28, start.day + 1))
        recur["BYSETPOS"] = -1
    if freq == "YEARLY" and start.month == 2 and start.day == 29:
        recur["BYMONTH"] = 2
        recur["BYMONTHDAY"] = [28, 29]
        recur["BYSETPOS"] = -1
    last = action.get("end_date")
    if last:
        if all_day:
            recur["UNTIL"] = last.date()
        else:   # RFC 5545: with a TZID start, UNTIL is UTC. End of the last local day.
            end_local = dt.datetime.combine(last.date(), dt.time(23, 59, 59), tzinfo=tz)
            recur["UNTIL"] = end_local.astimezone(UTC)
    return vRecur(recur)


def _times(action):
    """(start, end, all_day) as naive local datetimes / dates."""
    start, minutes = action["start_date"], action_minutes(action)
    if start.time() == dt.time(0) and not minutes:
        return start.date(), start.date() + dt.timedelta(days=1), True
    return start, start + (dt.timedelta(minutes=minutes) if minutes else DEFAULT_DURATION), False


def _open_pause_from(action):
    """The first day of the pause that has no end yet, or None."""
    return min((dt.date.fromisoformat(p["from"]) for p in action.get("pauses") or [] if not p.get("until")), default=None)


def _paused_starts(action):
    """The days the series would fall on inside its finished pauses."""
    series = {**action, "pauses": []}
    days = set()
    for pause in action.get("pauses") or []:
        if pause.get("until"):
            days.update(occurrences(series, dt.date.fromisoformat(pause["from"]),
                                    dt.date.fromisoformat(pause["until"]) - dt.timedelta(days=1)))
    return sorted(days)


def _on_first_day(action):
    """An event's DTSTART counts as an occurrence, so a series on `weekdays` starts on the first of them (its weeks
    keep their count: RFC 5545 weeks start on Monday too). None when it ends before that."""
    if not action.get("repeat") or not action.get("weekdays"):
        return action
    start = action["start_date"]
    days = occurrences({**action, "pauses": []}, start.date(), start.date() + dt.timedelta(days=14))
    if not days:
        return None
    return {**action, "duration_minutes": action_minutes(action), "start_date": dt.datetime.combine(days[0], start.time())}


def _shown(action):
    """The action as the calendar shows it (an open pause ends the series), or None when nothing of it is left."""
    paused = _open_pause_from(action)
    if paused is None:
        pass
    elif paused <= action["start_date"].date():
        return None
    elif action.get("repeat"):
        last = action.get("end_date")
        before = dt.datetime.combine(paused - dt.timedelta(days=1), dt.time())
        action = {**action, "duration_minutes": action_minutes(action),
                  "end_date": min(last, before) if last else before}
    if not action.get("repeat") and not occurrences(action, action["start_date"].date(), action["start_date"].date()):
        return None
    return action


def _ended_long_ago(action, now_local):
    if action.get("repeat"):
        last = action.get("end_date")
        if not last:
            return False
    else:
        last = max(action["start_date"], action.get("end_date") or action["start_date"])
    return last < now_local - KEEP_PAST


def _utc(value):
    return value.replace(tzinfo=UTC) if value and value.tzinfo is None else value


def build_calendar(actions, goals, values, tz, app_url=None, now=None):
    """`actions`: the user's active actions; `goals`/`values`: {id: title}; `tz`: ZoneInfo. Returns bytes."""
    now = now or dt.datetime.now(UTC)
    now_local = now.astimezone(tz).replace(tzinfo=None)
    cal = Calendar()
    cal.add("prodid", PRODID)
    cal.add("version", "2.0")
    cal.add("calscale", "GREGORIAN")
    cal.add("method", "PUBLISH")
    cal.add("x-wr-calname", "CoreSync")
    cal.add("x-wr-timezone", tz.key)
    cal.add("refresh-interval", REFRESH, parameters={"VALUE": "DURATION"})
    cal.add("x-published-ttl", REFRESH)

    events, first_day, timed = [], None, False
    for action in sorted(actions, key=lambda a: (a.get("start_date") or dt.datetime.max, a["_id"])):
        if not action.get("start_date"):
            continue
        action = _shown(action)
        action = action and _on_first_day(action)
        if action is None or _ended_long_ago(action, now_local):
            continue
        start, end, all_day = _times(action)
        event = Event()
        event.add("uid", f"{action['_id']}@coresync")
        event.add("dtstamp", now)
        event.add("summary", action.get("summary") or "")
        if all_day:
            event.add("dtstart", start)
            event.add("dtend", end)
        else:
            timed = True
            event.add("dtstart", start.replace(tzinfo=tz))
            event.add("dtend", end.replace(tzinfo=tz))
        if action.get("repeat"):
            recur = rrule(action, tz, all_day)
            if recur is None:
                continue
            event.add("rrule", recur)
            skipped = _paused_starts(action)
            if skipped:
                event.add("exdate", skipped if all_day else
                          [dt.datetime.combine(day, start.time(), tzinfo=tz) for day in skipped])
        path = " › ".join(t for t in (values.get(action.get("value_id")), goals.get(action.get("goal_id"))) if t)
        if path:
            event.add("description", path)
        if app_url:
            event.add("url", app_url)
        if action.get("last_modified_date"):
            event.add("last-modified", _utc(action["last_modified_date"]))
        event.add("sequence", int(action.get("version") or 0))
        event.add("transp", "TRANSPARENT")       # don't block the user's free/busy time
        events.append(event)
        day = action["start_date"].date()
        first_day = day if first_day is None or day < first_day else first_day

    if timed:
        last_day = now_local.date() + dt.timedelta(days=366 * 15)
        cal.add_component(Timezone.from_tzid(tz.key, first_date=min(first_day, now_local.date()) - dt.timedelta(days=1),
                                             last_date=last_day))
    for event in events:
        cal.add_component(event)
    return cal.to_ical()


def etag_for(body):
    """Changes only with the calendar: DTSTAMP is the time of this answer, so it doesn't count."""
    content = b"\r\n".join(line for line in body.split(b"\r\n") if not line.startswith(b"DTSTAMP"))
    return '"' + hashlib.sha256(content).hexdigest()[:32] + '"'
