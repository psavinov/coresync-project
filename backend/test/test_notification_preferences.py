"""Notification preferences API (I-08.05)."""
import datetime as dt

from helpers import body
from notifications import preferences as prefs


def test_defaults_and_partial_update(client, db, headers):
    data = body(client.get("/users/u1/notification-preferences", headers=headers))
    assert data["types"]["reminder.due"] == {"in_app": True, "push": True, "email": "off"}
    assert data["types"]["security.alert"]["email"] == "instant" and data["quiet_hours"] is None
    resp = client.patch("/users/u1/notification-preferences", headers=headers, json={
        "types": {"reminder.due": {"push": False}, "report.ready": {"email": "weekly"}},
        "quiet_hours": {"start": "22:00", "end": "07:00"}, "morning_summary": "08:30"})
    assert resp.status_code == 200, body(resp)
    data = body(resp)
    assert data["types"]["reminder.due"] == {"in_app": True, "push": False, "email": "off"}
    assert data["types"]["report.ready"]["email"] == "weekly"
    assert data["quiet_hours"] == {"start": "22:00", "end": "07:00"} and data["morning_summary"] == "08:30"
    cleared = body(client.patch("/users/u1/notification-preferences", headers=headers,
                                json={"quiet_hours": None, "morning_summary": None}))
    assert cleared["quiet_hours"] is None and cleared["morning_summary"] is None
    assert cleared["types"]["reminder.due"]["push"] is False          # untouched fields keep their value


def test_validation_of_enums_and_time_ranges(client, headers):
    for bad in ({"types": {"spam.type": {"push": True}}}, {"types": {"reminder.due": {"email": "hourly"}}},
                {"types": {"reminder.due": {"sms": True}}}, {"quiet_hours": {"start": "25:00", "end": "07:00"}},
                {"quiet_hours": {"start": "7:00", "end": "08:00"}}, {"quiet_hours": {"start": "22:00", "end": "22:00"}},
                {"quiet_hours": {"start": "22:00"}}, {"morning_summary": "8am"}, {"colour": "red"},
                {"types": {"security.alert": {"email": "off"}}}, {"types": {"security.alert": {"in_app": False}}}):
        resp = client.patch("/users/u1/notification-preferences", headers=headers, json=bad)
        assert resp.status_code == 400 and body(resp)["code"] == "VALIDATION_ERROR", bad
    ok = client.patch("/users/u1/notification-preferences", headers=headers,
                      json={"types": {"security.alert": {"push": False}}})
    assert ok.status_code == 200


def test_router_helpers(db):
    stored = prefs.update(db, "u1", {"types": {"reminder.due": {"email": "daily", "push": False}},
                                     "quiet_hours": {"start": "22:00", "end": "07:00"}})
    assert prefs.allows(stored, "reminder.due", "email") and not prefs.allows(stored, "reminder.due", "push")
    assert not prefs.allows(stored, "report.ready", "email") and prefs.allows(stored, "security.alert", "email")
    assert prefs.in_quiet_hours(stored, dt.time(23, 30)) and prefs.in_quiet_hours(stored, dt.time(6, 59))
    assert not prefs.in_quiet_hours(stored, dt.time(7, 0)) and not prefs.in_quiet_hours(stored, dt.time(12, 0))
    day = {"quiet_hours": {"start": "13:00", "end": "14:00"}}
    assert prefs.in_quiet_hours(day, dt.time(13, 30)) and not prefs.in_quiet_hours(day, dt.time(14, 0))
    assert not prefs.in_quiet_hours({"quiet_hours": None}, dt.time(3, 0))
