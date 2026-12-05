"""Build the ICS document for one user's actions (I-15.08, RFC 5545).

Action `start_date`/`end_date` are the user's local wall-clock times (util/time_util), so events are written with
`TZID=<the user's zone>` plus a VTIMEZONE generated from zoneinfo (Outlook needs it; Apple and Google accept it).

* One-off action: one event, `start_date` → `end_date` (30 min when there's no later end).
* Repeating action: one event with an RRULE; `end_date` is the last day (UNTIL), its time of day the end time.
  Rules match util/date_util.matches_recurrence, including its clamping: a monthly action on the 31st falls on the
  last day of shorter months (`BYMONTHDAY=28,29,30,31;BYSETPOS=-1`), a yearly one on Feb 29 on Feb 28.
* Midnight start with no end time → all-day event.
* Archived actions and ones that ended more than `KEEP_PAST` ago are left out.
"""
import datetime as dt
import hashlib

from icalendar import Calendar, Event, Timezone, vRecur

from util.time_util import UTC

PRODID = "-//CoreSync//Calendar feed 1.0//EN"
DEFAULT_DURATION = dt.timedelta(minutes=30)
KEEP_PAST = dt.timedelta(days=90)
REFRESH = dt.timedelta(hours=1)
FREQ = {"daily": ("DAILY", 1), "weekly": ("WEEKLY", 1), "bi-weekly": ("WEEKLY", 2), "monthly": ("MONTHLY", 1),
        "yearly": ("YEARLY", 1)}


def rrule(action, tz, all_day):
    """The RRULE dict for a repeating action, or None for unknown rules."""
    rule = FREQ.get(action.get("repeat_rule") or "")
    if rule is None:
        return None
    freq, interval = rule
    recur = {"FREQ": freq}
    if interval > 1:
        recur["INTERVAL"] = interval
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
    start = action["start_date"]
    end = action.get("end_date")
    if action.get("repeat"):   # end_date = last day; its time of day = end time
        end = dt.datetime.combine(start.date(), end.time()) if end else None
    all_day = start.time() == dt.time(0) and (end is None or end.time() == dt.time(0))
    if all_day:
        return start.date(), start.date() + dt.timedelta(days=1), True
    if end is None or end <= start:
        end = start + DEFAULT_DURATION
    return start, end, False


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
        if not action.get("start_date") or _ended_long_ago(action, now_local):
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
    return '"' + hashlib.sha256(body).hexdigest()[:32] + '"'
