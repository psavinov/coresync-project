"""Morning summary (I-08.21): one notification per day at the user's time, replacing per-action reminders."""
import datetime as dt
from zoneinfo import ZoneInfo

import pytest

from helpers import action_doc
from notifications import morning
from util import reminder_schedule as rs
from util.pubsub import InProcessPubSub, set_pubsub

MADRID = ZoneInfo("Europe/Madrid")
NOW = dt.datetime(2024, 5, 10, 4, 0)            # 06:00 in Madrid


@pytest.fixture
def ctx(app):
    set_pubsub(app, InProcessPubSub())
    with app.app_context():
        yield
    set_pubsub(app, None)


def seed(db, language="en"):
    db.users.update_one({"_id": "u1"}, {"$set": {"timezone": "Europe/Madrid", "language": language}})
    db.actions.insert_many([
        action_doc(_id="a1", repeat=True, repeat_rule="daily", start_date=dt.datetime(2024, 5, 1, 9), end_date=None),
        action_doc(_id="a2", repeat=True, repeat_rule="daily", start_date=dt.datetime(2024, 5, 1, 18), end_date=None),
        action_doc(_id="a3", start_date=dt.datetime(2024, 5, 10, 12), end_date=dt.datetime(2024, 5, 10, 13)),
        action_doc(_id="a4", start_date=dt.datetime(2024, 5, 11, 12), end_date=dt.datetime(2024, 5, 11, 13)),  # tomorrow
    ])
    db.action_logs.insert_one({"_id": "l1", "user_id": "u1", "action_id": "a3", "goal_id": "g1", "value_id": "v1",
                               "occurrence_date": "2024-05-10", "status": "done"})


def summaries(db):
    return list(db.notifications.find({"i18n.code": "MORNING_SUMMARY"}))


def test_setting_the_time_schedules_it_at_that_local_time_and_clearing_removes_it(client, db, headers):
    seed(db)
    resp = client.patch("/users/u1/notification-preferences", headers=headers, json={"morning_summary": "07:30"})
    assert resp.status_code == 200
    row = db.schedules.find_one({"kind": "morning_summary", "user_id": "u1"})
    local = row["next_run_at"].replace(tzinfo=dt.timezone.utc).astimezone(MADRID)
    assert (local.hour, local.minute) == (7, 30) and row["tz"] == "Europe/Madrid"
    client.patch("/users/u1/notification-preferences", headers=headers, json={"morning_summary": None})
    assert db.schedules.find_one({"kind": "morning_summary"}) is None


def test_exactly_one_summary_per_day_counting_open_actions_due_today(db, user, ctx):
    seed(db)
    db.notification_preferences.insert_one({"_id": "u1", "morning_summary": "07:30"})
    run_at = dt.datetime(2024, 5, 10, 5, 30)
    doc = morning.send(db, "u1", run_at, now=run_at)
    assert doc["i18n"] == {"code": "MORNING_SUMMARY", "params": {"count": 2, "summary": "You have 2 actions today"}}
    assert doc["type"] == "reminder.due" and doc["dedupe_key"] == "morning:u1:2024-05-10"
    assert morning.send(db, "u1", run_at, now=run_at) == "duplicate"           # retried / duplicated job
    assert len(summaries(db)) == 1


def test_summary_edge_cases(db, user, ctx):
    seed(db, language="es")
    run_at = dt.datetime(2024, 5, 10, 5, 30)
    assert morning.send(db, "u1", run_at, now=run_at) == "off"
    db.notification_preferences.insert_one({"_id": "u1", "morning_summary": "07:30"})
    assert morning.send(db, "u1", run_at, now=run_at + dt.timedelta(hours=7)) == "late"
    db.action_logs.insert_many([{"_id": f"l{a}", "user_id": "u1", "action_id": a, "goal_id": "g1", "value_id": "v1",
                                 "occurrence_date": "2024-05-10", "status": "skipped"} for a in ("a1",)])
    doc = morning.send(db, "u1", run_at, now=run_at)
    assert doc["i18n"]["params"]["summary"] == "Hoy tienes 1 acción"
    db.actions.update_many({}, {"$set": {"archived_at": dt.datetime(2024, 5, 10)}})     # archived actions don't count
    tomorrow = dt.datetime(2024, 5, 11, 5, 30)
    assert morning.send(db, "u1", tomorrow, now=tomorrow) == "nothing_due"
    assert morning.send(db, "nobody", run_at, now=run_at) == "off"


def test_per_action_reminders_are_suppressed_while_the_summary_is_on(db, user, ctx):
    seed(db)
    action = db.actions.find_one({"_id": "a1"})
    rs.sync_action(db, action, MADRID, NOW)
    db.notification_preferences.insert_one({"_id": "u1", "morning_summary": "07:30"})
    assert rs.run_due(db, "w1", dt.datetime(2024, 5, 10, 7, 1)) == {"summarized": 1}
    assert not db.notifications.find_one({"i18n.code": "REMINDER_DUE"})
    db.notification_preferences.update_one({"_id": "u1"}, {"$set": {"morning_summary": None}})
    assert rs.run_due(db, "w1", dt.datetime(2024, 5, 11, 7, 1)) == {"sent": 1}


def test_daily_sync_repairs_schedules(db, user):
    db.users.update_one({"_id": "u1"}, {"$set": {"timezone": "Europe/Madrid"}})
    db.notification_preferences.insert_one({"_id": "u1", "morning_summary": "08:00"})
    db.schedules.insert_one({"kind": "morning_summary", "user_id": "ghost", "next_run_at": NOW, "tz": "UTC"})
    assert morning.ensure_schedules(db, NOW) == 2
    assert [r["user_id"] for r in db.schedules.find({"kind": "morning_summary"})] == ["u1"]
    assert morning.ensure_schedules(db, NOW) == 0


def test_the_setup_answer_sends_one_email_on_a_day_with_actions_and_none_otherwise(client, db, headers, ctx, monkeypatch):
    """I-08.22: "Email me my day" at the end of setup saves exactly this patch."""
    from notifications import router
    sent = []
    monkeypatch.setitem(router.SENDERS, "email", lambda _db, n, _user: sent.append(n["i18n"]["code"]) or "id")
    resp = client.patch("/users/u1/notification-preferences", headers=headers,
                        json={"morning_summary": "07:30", "types": {"reminder.due": {"email": "instant"}}})
    assert resp.status_code == 200
    run_at = dt.datetime(2024, 5, 10, 5, 30)
    assert morning.send(db, "u1", run_at, now=run_at) == "nothing_due"
    seed(db)
    doc = morning.send(db, "u1", run_at, now=run_at)
    for _ in range(2):
        router.route(db, doc["_id"], now=run_at + dt.timedelta(minutes=3))
    assert sent == ["MORNING_SUMMARY"]
