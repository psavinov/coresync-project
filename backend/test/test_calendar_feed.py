"""Private ICS calendar feed (I-15.08)."""
import datetime as dt
from zoneinfo import ZoneInfo

import pytest
from dateutil.rrule import rrulestr
from helpers import action_doc, body, goal_doc, value_doc
from icalendar import Calendar

from calendar_feed.ics import build_calendar, etag_for
from report.occurrences import occurrences

BERLIN = ZoneInfo("Europe/Berlin")
NOW = dt.datetime(2026, 12, 5, 12, 0, tzinfo=dt.timezone.utc)


def feed_token(client, headers):
    resp = client.post("/users/u1/calendar-feed", headers=headers)
    assert resp.status_code == 201
    url = body(resp)["url"]
    return url, url.rsplit("/", 1)[1][:-len(".ics")]


def parse(raw):
    return Calendar.from_ical(raw)


def events(cal):
    return {str(e["uid"]): e for e in cal.walk("VEVENT")}


def test_the_etag_changes_with_the_calendar_not_with_the_clock():
    """An app that asks again later gets 304 unless an action changed."""
    def tag(minute, **change):
        action = action_doc(start_date=dt.datetime(2026, 12, 10, 9), end_date=dt.datetime(2026, 12, 10, 10), **change)
        return etag_for(build_calendar([action], {}, {}, ZoneInfo("Europe/Madrid"), now=dt.datetime(2026, 12, 10, 8, minute, tzinfo=dt.timezone.utc)))
    assert tag(0) == tag(45) != tag(45, summary="Something else")


# --- the feed endpoint -------------------------------------------------------------------------------------------

def test_subscribe_fetch_regenerate_revoke(client, db, headers):
    db.values.insert_one(value_doc())
    db.goals.insert_one(goal_doc())
    db.actions.insert_one(action_doc(start_date=dt.datetime(2026, 12, 10, 9), end_date=dt.datetime(2026, 12, 10, 10)))
    url, token = feed_token(client, headers)
    assert url.endswith(f"/api/v1/calendar/{token}.ics") and len(token) >= 40

    resp = client.get(f"/api/v1/calendar/{token}.ics")             # no login: the token is the credential
    assert resp.status_code == 200
    assert resp.content_type == "text/calendar; charset=utf-8"
    assert resp.headers["X-Robots-Tag"] == "noindex" and "private" in resp.headers["Cache-Control"]
    event = events(parse(resp.data))["a1@coresync"]
    assert str(event["summary"]) == "Do it" and str(event["description"]) == "Family › Goal"
    assert db.calendar_feeds.find_one({})["last_fetched_at"] is not None

    again = client.get(f"/api/v1/calendar/{token}.ics", headers={"If-None-Match": resp.headers["ETag"]})
    assert again.status_code == 304

    state = body(client.get("/users/u1/calendar-feed", headers=headers))
    assert state["enabled"] and state["url"] == url

    new_url, new_token = feed_token(client, headers)                 # regenerate: the old URL stops working
    assert new_token != token
    assert client.get(f"/api/v1/calendar/{token}.ics").status_code == 404
    assert client.get(f"/api/v1/calendar/{new_token}.ics").status_code == 200

    assert client.delete("/users/u1/calendar-feed", headers=headers).status_code == 204
    assert client.get(f"/api/v1/calendar/{new_token}.ics").status_code == 404      # revoked → 404
    assert body(client.get("/users/u1/calendar-feed", headers=headers)) == {
        "enabled": False, "url": None, "created_at": None, "last_fetched_at": None}


def test_unknown_tokens_404_and_the_token_is_not_stored_in_clear(client, db, headers):
    assert client.get("/api/v1/calendar/" + "x" * 43 + ".ics").status_code == 404
    assert client.get("/api/v1/calendar/short.ics").status_code == 404
    _, token = feed_token(client, headers)
    assert token not in str(db.calendar_feeds.find_one({}))


def test_management_needs_login_and_own_user(client, headers, other_user):
    assert client.post("/users/u1/calendar-feed").status_code == 401
    assert client.post("/users/u2/calendar-feed", headers=headers).status_code in (403, 404)


def test_archived_actions_are_left_out(client, db, headers):
    db.actions.insert_many([action_doc(start_date=dt.datetime(2026, 12, 10, 9)),
                            action_doc(_id="a2", start_date=dt.datetime(2026, 12, 11, 9), archived_at=dt.datetime(2026, 12, 1))])
    _, token = feed_token(client, headers)
    assert set(events(parse(client.get(f"/api/v1/calendar/{token}.ics").data))) == {"a1@coresync"}


def test_erased_with_the_account_and_hidden_in_the_export(client, db, headers):
    from util.account_deletion import OWNED_BY_USER_ID
    from util.data_export import SECRET_IDS, _clean
    assert "calendar_feeds" in OWNED_BY_USER_ID and "calendar_feeds" in SECRET_IDS
    feed_token(client, headers)
    cleaned = _clean("calendar_feeds", db.calendar_feeds.find_one({}))
    assert "_id" not in cleaned and "secret" not in cleaned


# --- the ICS document --------------------------------------------------------------------------------------------

def build(*actions, tz=BERLIN, now=NOW):
    return parse(build_calendar(list(actions), {"g1": "Goal"}, {"v1": "Family"}, tz, now=now))


def test_timed_one_off_uses_the_users_zone_with_a_vtimezone():
    cal = build(action_doc(start_date=dt.datetime(2026, 12, 10, 9, 0), end_date=dt.datetime(2026, 12, 10, 10, 30)))
    event = events(cal)["a1@coresync"]
    assert event.decoded("dtstart") == dt.datetime(2026, 12, 10, 9, 0, tzinfo=BERLIN)
    assert event.decoded("dtend") - event.decoded("dtstart") == dt.timedelta(minutes=90)
    assert event["dtstart"].params["TZID"] == "Europe/Berlin"
    assert [str(tz["tzid"]) for tz in cal.walk("VTIMEZONE")] == ["Europe/Berlin"]
    assert str(cal["x-wr-calname"]) == "CoreSync" and "rrule" not in event


def test_no_end_means_30_minutes_and_midnight_means_all_day():
    cal = build(action_doc(start_date=dt.datetime(2026, 12, 10, 9), end_date=None),
                action_doc(_id="a2", start_date=dt.datetime(2026, 12, 11), end_date=None))
    timed, all_day = events(cal)["a1@coresync"], events(cal)["a2@coresync"]
    assert timed.decoded("dtend") - timed.decoded("dtstart") == dt.timedelta(minutes=30)
    assert all_day.decoded("dtstart") == dt.date(2026, 12, 11) and all_day.decoded("dtend") == dt.date(2026, 12, 12)


def test_long_past_actions_are_dropped_but_open_ended_series_stay():
    cal = build(action_doc(start_date=dt.datetime(2025, 1, 1, 9), end_date=dt.datetime(2025, 1, 1, 10)),
                action_doc(_id="a2", repeat=True, repeat_rule="weekly", start_date=dt.datetime(2024, 1, 1, 9),
                           end_date=None))
    assert set(events(cal)) == {"a2@coresync"}


CASES = [
    ("daily", dt.datetime(2026, 3, 20, 7, 30), dt.datetime(2026, 4, 10, 8, 0)),       # crosses the DST change
    ("weekly", dt.datetime(2026, 1, 6, 18, 0), None),
    ("bi-weekly", dt.datetime(2026, 1, 6, 18, 0), dt.datetime(2026, 9, 1, 19, 0)),
    ("monthly", dt.datetime(2026, 1, 15, 9, 0), None),
    ("monthly", dt.datetime(2026, 1, 31, 9, 0), None),                                # → Feb 28, Apr 30, ...
    ("monthly", dt.datetime(2026, 1, 30, 9, 0), dt.datetime(2027, 6, 30, 9, 30)),
    ("monthly", dt.datetime(2026, 1, 29, 9, 0), None),
    ("yearly", dt.datetime(2024, 2, 29, 9, 0), None),                                 # → Feb 28 in other years
    ("yearly", dt.datetime(2026, 7, 4, 0, 0), None),                                  # all-day series
]


@pytest.mark.parametrize("rule, start, end", CASES)
def test_rrules_expand_to_exactly_the_days_the_app_counts(rule, start, end):
    action = action_doc(repeat=True, repeat_rule=rule, start_date=start, end_date=end)
    event = events(build(action, now=dt.datetime(2024, 1, 1, tzinfo=dt.timezone.utc)))["a1@coresync"]
    first = event.decoded("dtstart")
    rule_text = event["rrule"].to_ical().decode()
    expanded = rrulestr(rule_text, dtstart=first)
    window_end = dt.date(2030, 12, 31)
    got = [d.date() if isinstance(d, dt.datetime) else d
           for d in expanded.between(first if isinstance(first, dt.datetime) else dt.datetime.combine(first, dt.time()),
                                     dt.datetime.combine(window_end, dt.time(23, 59), tzinfo=getattr(first, "tzinfo", None)),
                                     inc=True)]
    assert got == occurrences(action, start.date(), window_end), rule_text
    if isinstance(first, dt.datetime):
        assert first.tzinfo == BERLIN and all(d.hour == start.hour for d in expanded.between(
            first, first + dt.timedelta(days=60), inc=True))                      # same local time across DST


def test_until_is_utc_for_timed_series_and_includes_the_last_day():
    action = action_doc(repeat=True, repeat_rule="daily", start_date=dt.datetime(2026, 12, 1, 22, 30),
                        end_date=dt.datetime(2026, 12, 3, 23, 0))
    event = events(build(action))["a1@coresync"]
    until = event["rrule"]["UNTIL"][0]
    assert until.tzinfo is not None and until.utcoffset() == dt.timedelta(0)
    assert event.decoded("dtend") - event.decoded("dtstart") == dt.timedelta(minutes=30)
    days = list(rrulestr(event["rrule"].to_ical().decode(), dtstart=event.decoded("dtstart")))
    assert [d.date() for d in days] == [dt.date(2026, 12, 1), dt.date(2026, 12, 2), dt.date(2026, 12, 3)]


def test_text_is_escaped_and_lines_folded():
    long = "Call mum, then; write\\notes " + "x" * 120
    raw = build_calendar([action_doc(summary=long, start_date=dt.datetime(2026, 12, 10, 9))], {}, {}, BERLIN, now=NOW)
    assert all(len(line) <= 75 for line in raw.split(b"\r\n"))
    unfolded = raw.replace(b"\r\n ", b"")
    assert b"SUMMARY:Call mum\\, then\\; write\\\\notes " in unfolded      # RFC 5545 escapes for , ; \\
    plain = "Call mum, then; write notes " + "x" * 120          # icalendar's parser mangles "\\n" on read-back
    raw = build_calendar([action_doc(summary=plain, start_date=dt.datetime(2026, 12, 10, 9))], {}, {}, BERLIN, now=NOW)
    assert str(events(parse(raw))["a1@coresync"]["summary"]) == plain


def test_utc_users_and_an_empty_calendar():
    assert build(tz=ZoneInfo("UTC")).walk("VEVENT") == []
    cal = build(action_doc(start_date=dt.datetime(2026, 12, 10, 9)), tz=ZoneInfo("UTC"))
    assert events(cal)["a1@coresync"].decoded("dtstart").utcoffset() == dt.timedelta(0)
