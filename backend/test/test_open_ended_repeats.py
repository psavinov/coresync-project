"""I-04.28: repeating actions without an end date, `duration_minutes`, and renewing an ended one."""
import datetime as dt
from zoneinfo import ZoneInfo

import pytest
from helpers import action_doc, body, goal_doc, value_doc
from icalendar import Calendar

from calendar_feed.ics import build_calendar
from report.occurrences import aggregate, occurrences
from util.date_util import action_minutes, is_action_due
from util.time_util import utcnow

BERLIN = ZoneInfo("Europe/Berlin")
D = dt.date


def _daily(**extra):
    return action_doc(**{"repeat": True, "repeat_rule": "daily", "start_date": dt.datetime(2026, 1, 1, 7),
                         "end_date": None, **extra})


def _event(action, now=dt.datetime(2026, 1, 1, tzinfo=dt.timezone.utc)):
    found = Calendar.from_ical(build_calendar([action], {}, {}, BERLIN, now=now)).walk("VEVENT")
    return found[0] if found else None


@pytest.fixture
def plan(db):
    db.values.insert_one(value_doc())
    db.goals.insert_one(goal_doc())


def test_an_open_ended_action_is_still_due_after_12_weeks(client, db, headers, plan):
    resp = client.post("/users/u1/actions", headers=headers, json={
        "goal_id": "g1", "summary": "Walk", "type": "min", "repeat": True, "repeat_rule": "weekly",
        "start_date": "2026-01-05T07:00:00", "duration_minutes": 20})
    assert resp.status_code == 200, resp.get_json()
    saved = db.actions.find_one({})
    assert saved.get("end_date") is None and saved["duration_minutes"] == 20
    assert is_action_due(saved, D(2026, 1, 5) + dt.timedelta(weeks=40))


@pytest.mark.parametrize("minutes", [0, -5, 1441, "soon"])
def test_a_duration_is_1_minute_to_a_day(client, headers, plan, minutes):
    resp = client.post("/users/u1/actions", headers=headers, json={
        "goal_id": "g1", "summary": "Walk", "type": "min", "start_date": "2026-01-05T07:00:00", "duration_minutes": minutes})
    assert resp.status_code == 400 and resp.get_json()["code"] == "VALIDATION_ERROR"


def test_clients_cannot_write_pauses(client, db, headers, plan):
    pauses = [{"from": "2026-01-01", "until": "2026-02-01", "source": "renew"}]
    created = body(client.post("/users/u1/actions", headers=headers, json={
        "goal_id": "g1", "summary": "Walk", "type": "min", "start_date": "2026-01-05T07:00:00", "pauses": pauses}))
    client.patch(f"/users/u1/actions/{created['_id']}", headers=headers, json={"pauses": pauses})
    assert not db.actions.find_one({"_id": created["_id"]}).get("pauses")


def test_action_minutes_explicit_then_the_old_end_time():
    start = dt.datetime(2026, 1, 5, 7)
    assert action_minutes(_daily(duration_minutes=45, end_date=dt.datetime(2026, 3, 1, 9))) == 45
    assert action_minutes(_daily(start_date=start, end_date=dt.datetime(2026, 3, 1, 7, 30))) == 30
    assert action_minutes(_daily(start_date=start, end_date=dt.datetime(2026, 3, 1))) is None      # a day, no time
    assert action_minutes(_daily()) is None
    assert action_minutes(action_doc(start_date=start, end_date=dt.datetime(2026, 1, 5, 8, 30))) == 90
    assert action_minutes(action_doc(start_date=start, end_date=dt.datetime(2026, 1, 9))) is None  # days apart


def test_paused_days_are_not_due_and_not_expected():
    action = _daily(pauses=[{"from": "2026-01-03", "until": "2026-01-06", "source": "renew"}])
    assert occurrences(action, D(2026, 1, 1), D(2026, 1, 7)) == [D(2026, 1, d) for d in (1, 2, 6, 7)]
    assert is_action_due(action, D(2026, 1, 2)) and not is_action_due(action, D(2026, 1, 5))
    assert is_action_due(action, D(2026, 1, 6))
    assert occurrences(_daily(pauses=[{"from": "2026-01-03"}]), D(2026, 1, 1), D(2027, 1, 1))[-1] == D(2026, 1, 2)
    one_off = action_doc(start_date=dt.datetime(2026, 1, 4, 9), pauses=[{"from": "2026-01-03", "until": "2026-01-06"}])
    assert occurrences(one_off, D(2026, 1, 1), D(2026, 1, 9)) == []


def test_renew_goes_on_from_today_and_the_gap_is_not_missed(client, db, headers, plan):
    today = utcnow().date()                                                      # u1 has no timezone: UTC
    start, last = today - dt.timedelta(days=60), today - dt.timedelta(days=20)
    db.actions.insert_one(_daily(start_date=dt.datetime.combine(start, dt.time(7)),
                                 end_date=dt.datetime.combine(last, dt.time(7, 30)), notify=True))
    logs = [{"action_id": "a1", "occurrence_date": (start + dt.timedelta(days=i)).isoformat(), "status": "done"} for i in range(41)]
    before = aggregate([db.actions.find_one({})], logs, start, today - dt.timedelta(days=1))["total"]

    resp = client.post("/users/u1/actions/a1/renew", headers=headers)
    assert resp.status_code == 200 and resp.headers["ETag"] == '"1"'
    data = body(resp)
    assert data["end_date"] is None and data["duration_minutes"] == 30          # the old end time became a duration
    assert data["pauses"] == [{"from": (last + dt.timedelta(days=1)).isoformat(), "until": today.isoformat(), "source": "renew"}]
    saved = db.actions.find_one({})
    assert aggregate([saved], logs, start, today - dt.timedelta(days=1))["total"] == before   # follow-through unchanged
    assert is_action_due(saved, today)
    assert db.reminder_schedule.count_documents({"_id": "a1"}) == 1
    assert db.entity_changes.count_documents({"entity_id": "a1", "field": "end_date"}) == 1

    again = client.post("/users/u1/actions/a1/renew", headers=headers)           # not ended any more: unchanged
    assert again.status_code == 200 and body(again)["version"] == 1


def test_renew_the_day_after_the_end_needs_no_pause(client, db, headers, plan):
    yesterday = utcnow().date() - dt.timedelta(days=1)
    db.actions.insert_one(_daily(end_date=dt.datetime.combine(yesterday, dt.time())))
    assert body(client.post("/users/u1/actions/a1/renew", headers=headers))["pauses"] == []


def test_renew_leaves_running_and_one_off_actions_alone(client, db, headers, plan):
    db.actions.insert_many([_daily(), action_doc(_id="a2"), _daily(_id="a3", archived_at=dt.datetime(2026, 1, 1))])
    for action_id in ("a1", "a2"):
        assert client.post(f"/users/u1/actions/{action_id}/renew", headers=headers).status_code == 200
        assert "version" not in db.actions.find_one({"_id": action_id})
    assert client.post("/users/u1/actions/a3/renew", headers=headers).status_code == 404
    assert client.post("/users/u1/actions/nope/renew", headers=headers).status_code == 404


def test_renew_honours_if_match(client, db, headers, plan):
    db.actions.insert_one(_daily(end_date=dt.datetime(2026, 1, 9), version=4))
    stale = client.post("/users/u1/actions/a1/renew", headers={**headers, "If-Match": '"3"'})
    assert stale.status_code == 412 and db.actions.find_one({})["end_date"] is not None


def test_stop_reminding_an_open_ended_action_lasts(client, db, headers, plan):
    """Its skip used to end on the start day."""
    db.actions.insert_one(_daily())
    assert client.patch("/users/u1/actions/a1/notifications", headers=headers, json={"mode": 2}).status_code == 200
    assert db.reminder_skips.find_one({})["expire_at"].year == 9999


def test_the_feed_uses_the_duration_and_leaves_paused_days_out():
    event = _event(_daily(duration_minutes=45, pauses=[{"from": "2026-01-03", "until": "2026-01-05"}]))
    assert event.decoded("dtend") - event.decoded("dtstart") == dt.timedelta(minutes=45)
    assert "UNTIL" not in event["rrule"]
    assert [d.dt for d in event["exdate"].dts] == [dt.datetime(2026, 1, d, 7, tzinfo=BERLIN) for d in (3, 4)]
    whole_day = _event(_daily(start_date=dt.datetime(2026, 1, 1), pauses=[{"from": "2026-01-03", "until": "2026-01-04"}]))
    assert [d.dt for d in whole_day["exdate"].dts] == [D(2026, 1, 3)]


def test_an_open_pause_ends_the_series_in_the_feed():
    event = _event(_daily(end_date=dt.datetime(2026, 6, 1, 7, 30), pauses=[{"from": "2026-01-10"}]))
    assert event["rrule"]["UNTIL"][0] == dt.datetime(2026, 1, 9, 22, 59, 59, tzinfo=dt.timezone.utc)
    assert event.decoded("dtend") - event.decoded("dtstart") == dt.timedelta(minutes=30)
    assert _event(_daily(pauses=[{"from": "2026-01-01"}])) is None                 # paused from the start
    assert _event(action_doc(start_date=dt.datetime(2026, 1, 4, 9), pauses=[{"from": "2026-01-03", "until": "2026-01-06"}])) is None
