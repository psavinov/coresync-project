"""Daily and weekly digest emails (I-11.08)."""
import datetime as dt

import pytest
from freezegun import freeze_time

from notifications import digests, preferences
from notifications.router import route
from notifications.service import notify
from util.pubsub import InProcessPubSub, set_pubsub

RUN_AT = dt.datetime(2026, 5, 12, 6, 0)      # 08:00 in Madrid (CEST)


@pytest.fixture
def ctx(app, db, user, outbox):
    set_pubsub(app, InProcessPubSub())
    db.users.update_one({"_id": "u1"}, {"$set": {"email": "ann@example.com", "timezone": "Europe/Madrid", "name": "Ann"}})
    preferences.update(db, "u1", {"types": {"reminder.due": {"email": "daily"}, "report.ready": {"email": "weekly"}}})
    with app.app_context():
        yield outbox
    set_pubsub(app, None)


def queue_items(db, codes=("Call mom", "Gym")):
    docs = [notify("u1", "reminder.due", "REMINDER_DUE", {"summary": s}, db=db) for s in codes]
    for d in docs:
        assert route(db, d["_id"])["email"] == "digest:daily"
    return docs


@freeze_time("2026-05-12 06:00:00")
def test_one_digest_per_period_with_every_pending_item(db, ctx):
    outbox = ctx
    docs = queue_items(db)
    assert digests.send_digest(db, "u1", "daily", RUN_AT) == "sent"
    [mail] = outbox
    text = mail.get_body(("plain",)).get_content()
    assert mail["Subject"] == "Your CoreSync summary today"
    assert "- Reminder: Call mom" in text and "- Reminder: Gym" in text
    assert mail["List-Unsubscribe-Post"] == "List-Unsubscribe=One-Click"
    assert all(db.deliveries.find_one({"notification_id": d["_id"], "channel": "email"})["status"] == "sent" for d in docs)
    queue_items(db, ("Late one",))
    assert digests.send_digest(db, "u1", "daily", RUN_AT) == "exists"     # at most one per period
    assert len(outbox) == 1


@freeze_time("2026-05-12 06:00:00")
def test_empty_read_quiet_and_opted_out(db, ctx):
    outbox = ctx
    assert digests.send_digest(db, "u1", "daily", RUN_AT) == "empty"
    [read] = queue_items(db, ("Read already",))
    db.notifications.update_one({"_id": read["_id"]}, {"$set": {"read_at": dt.datetime(2026, 5, 12, 5)}})
    assert digests.send_digest(db, "u1", "daily", RUN_AT) == "empty"     # read in the app: not mailed
    assert db.deliveries.find_one({"notification_id": read["_id"]})["status"] == "suppressed"
    queue_items(db, ("Waits",))
    preferences.update(db, "u1", {"quiet_hours": {"start": "07:00", "end": "09:00"}})
    assert digests.send_digest(db, "u1", "daily", RUN_AT) == "quiet"     # stays pending
    preferences.update(db, "u1", {"quiet_hours": None})
    db.users.update_one({"_id": "u1"}, {"$set": {"email_preferences": {"digest": False}}})
    assert digests.send_digest(db, "u1", "daily", RUN_AT) == "opted_out"
    assert outbox == []
    assert digests.send_digest(db, "ghost", "daily", RUN_AT) == "unknown_user"


def test_schedules_follow_preferences_and_local_times(db, ctx):
    with freeze_time("2026-05-11 12:00:00"):
        digests.ensure_schedules(db)
    rows = {r["kind"]: r for r in db.schedules.find({"user_id": "u1"})}
    assert rows["digest_daily"]["next_run_at"] == dt.datetime(2026, 5, 12, 6, 0)      # 08:00 CEST
    assert rows["digest_weekly"]["next_run_at"] == dt.datetime(2026, 5, 17, 16, 0)    # Sunday 18:00 CEST
    preferences.update(db, "u1", {"types": {"reminder.due": {"email": "off"}}})
    digests.ensure_schedules(db)
    assert {r["kind"] for r in db.schedules.find({"user_id": "u1"})} == {"digest_weekly"}


def test_lines_in_the_users_language():
    n = {"i18n": {"code": "REMINDER_DUE", "params": {"summary": "Позвонить маме"}}}
    assert digests.line_for(n, "ru") == "Напоминание: Позвонить маме"
    assert digests.line_for({"i18n": {"code": "WHATEVER", "params": {}}}, "es") == "Nueva notificación"
    assert digests.line_for({"i18n": {"code": "ROLE_CHANGED", "params": {}}}, "en") == "New notification"
