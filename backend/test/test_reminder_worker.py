"""Reminder scheduler worker loop (I-08.12)."""
import datetime as dt
from zoneinfo import ZoneInfo

import pytest

from helpers import action_doc
from util import reminder_schedule as rs
from util.pubsub import InProcessPubSub, set_pubsub

MADRID = ZoneInfo("Europe/Madrid")
T0 = dt.datetime(2024, 5, 10, 6, 59)          # 08:59 in Madrid


@pytest.fixture
def ctx(app):
    set_pubsub(app, InProcessPubSub())
    with app.app_context():
        yield
    set_pubsub(app, None)


def daily(db, _id="a1", **extra):
    action = action_doc(_id=_id, repeat=True, repeat_rule="daily", start_date=dt.datetime(2024, 5, 1, 9, 0),
                        end_date=None, **extra)
    db.actions.insert_one(action)
    rs.sync_action(db, action, MADRID, T0)
    return action


def reminders(db):
    return list(db.notifications.find({"type": "reminder.due"}))


def test_due_reminder_is_sent_once_and_moves_to_the_next_day(db, ctx):
    daily(db)
    assert rs.run_due(db, "w1", T0) == {}                                   # not due yet
    now = T0 + dt.timedelta(minutes=2)
    assert rs.run_due(db, "w1", now) == {"sent": 1}
    [n] = reminders(db)
    assert n["i18n"] == {"code": "REMINDER_DUE", "params": {"summary": "Do it"}} and n["priority"] == "high"
    assert n["dedupe_key"] == "reminder:a1:2024-05-10" and n["data"]["date"] == "2024-05-10"
    row = db.reminder_schedule.find_one({"_id": "a1"})
    assert row["next_fire_at"] == dt.datetime(2024, 5, 11, 7, 0) and row["lease_until"] is None
    assert rs.run_due(db, "w1", now) == {}


def test_no_duplicate_reminders_with_two_workers(db, ctx):
    daily(db)
    now = T0 + dt.timedelta(minutes=2)
    row_a = rs.lease_due(db, "worker-a", now)
    assert row_a is not None and rs.lease_due(db, "worker-b", now) is None          # held by A
    # A stalls past its lease; B takes the row over and sends.
    later = now + rs.LEASE + dt.timedelta(seconds=1)
    assert rs.run_due(db, "worker-b", later) == {"sent": 1}
    # A wakes up and finishes its stale lease: the dedupe key stops a second send, and A can't move the row.
    assert rs.fire(db, row_a, "worker-a", later) == "duplicate"
    assert len(reminders(db)) == 1
    assert db.reminder_schedule.find_one({"_id": "a1"})["next_fire_at"] == dt.datetime(2024, 5, 11, 7, 0)
    # interleaved runs on many rows: each reminder exactly once
    for i in range(2, 12):
        daily(db, _id=f"a{i}")
    tomorrow = dt.datetime(2024, 5, 11, 7, 1)
    a, b = rs.lease_due(db, "worker-a", tomorrow), rs.lease_due(db, "worker-b", tomorrow)
    assert a["_id"] != b["_id"]
    rs.fire(db, a, "worker-a", tomorrow)
    rs.fire(db, b, "worker-b", tomorrow)
    rs.run_due(db, "worker-a", tomorrow, limit=3)
    rs.run_due(db, "worker-b", tomorrow)
    keys = [n["dedupe_key"] for n in reminders(db)]
    assert len(keys) == len(set(keys)) == 2           # a1 on the 10th and 11th; a2–a11 were a day late: dropped
    assert rs.run_due(db, "worker-a", tomorrow) == {} and rs.run_due(db, "worker-b", tomorrow) == {}


def test_skips_check_ins_and_removed_actions(db, ctx):
    daily(db, "a1")
    daily(db, "a2")
    daily(db, "a3")
    one_off = action_doc(_id="a4", start_date=dt.datetime(2024, 5, 10, 9, 0), end_date=dt.datetime(2024, 5, 10, 10))
    db.actions.insert_one(one_off)
    rs.sync_action(db, one_off, MADRID, T0)
    db.reminder_skips.insert_one({"user_id": "u1", "action_id": "a1", "mode": 1, "expire_at": dt.datetime(2099, 1, 1)})
    db.action_logs.insert_one({"user_id": "u1", "action_id": "a2", "occurrence_date": "2024-05-10", "status": "done"})
    db.actions.update_one({"_id": "a3"}, {"$set": {"notify": False}})
    counts = rs.run_due(db, "w1", T0 + dt.timedelta(minutes=2))
    assert counts == {"skipped": 2, "removed": 1, "sent": 1}
    assert [n["data"]["action_id"] for n in reminders(db)] == ["a4"]
    assert db.reminder_schedule.find_one({"_id": "a3"}) is None
    assert db.reminder_schedule.find_one({"_id": "a4"}) is None                     # one-off: nothing left
    assert db.reminder_schedule.find_one({"_id": "a1"})["next_fire_at"] == dt.datetime(2024, 5, 11, 7, 0)


def test_late_reminders_are_dropped_but_the_schedule_moves_on(db, ctx):
    daily(db)
    assert rs.run_due(db, "w1", dt.datetime(2024, 5, 10, 14, 0)) == {"late": 1}     # 7 h late
    assert reminders(db) == []
    assert db.reminder_schedule.find_one({"_id": "a1"})["next_fire_at"] == dt.datetime(2024, 5, 11, 7, 0)


def test_job_runs_the_loop(db, ctx, monkeypatch):
    from jobs import reminders as job
    daily(db)
    monkeypatch.setattr(rs, "utcnow", lambda: T0 + dt.timedelta(minutes=5))
    assert job.send_due_reminders.fn() == {"sent": 1}
