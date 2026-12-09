"""Delivery router (I-11.07): the §11.1 channel matrix, presence, quiet hours, caps, retries."""
import datetime as dt
from zoneinfo import ZoneInfo

import pytest
from freezegun import freeze_time

from notifications import preferences
from notifications.router import decide, route, run
from notifications.service import notify
from util import deliveries
from util.pubsub import InProcessPubSub, set_pubsub

MADRID = ZoneInfo("Europe/Madrid")
NOON = dt.datetime(2024, 5, 10, 12, 0, tzinfo=MADRID)
NIGHT = dt.datetime(2024, 5, 10, 23, 30, tzinfo=MADRID)
USER = {"_id": "u1", "email": "ann@example.com", "subscribed_to_news": True}


def prefs(**types):
    p = {"types": {t: dict(v) for t, v in preferences.DEFAULTS["types"].items()},
         "quiet_hours": {"start": "22:00", "end": "07:00"}, "morning_summary": None}
    for t, channels in types.items():
        p["types"][t].update(channels)
    return p


def n(type_):
    return {"type": type_, "created_at": dt.datetime(2024, 5, 10, 10), "i18n": {"code": "X", "params": {}}}


# One row per line of the plans/11 §11.1 matrix (email column + push column), with the default preferences.
@pytest.mark.parametrize("type_, overrides, local, kw, expected", [
    # security alert: the email always goes, sent directly by the auth flow (never twice); push even at night
    ("security.alert", {}, NIGHT, {"seen": True}, {"email": "skip:transactional", "push": "skip:no_device"}),
    ("security.alert", {}, NIGHT, {"has_push_device": True}, {"email": "skip:transactional", "push": "send"}),
    # reminder: in-app + push by default; email optional instant
    ("reminder.due", {}, NOON, {"has_push_device": True}, {"email": "skip:off", "push": "send"}),
    ("reminder.due", {"email": "instant"}, NOON, {}, {"email": "send", "push": "skip:no_device"}),
    ("reminder.due", {"email": "instant"}, NIGHT, {"has_push_device": True}, {"email": "defer", "push": "defer"}),
    ("reminder.due", {"email": "instant"}, NOON, {"seen": True, "has_push_device": True},
     {"email": "skip:seen", "push": "skip:seen"}),
    ("reminder.due", {}, NOON, {"has_push_device": True, "recent_pushes": 1}, {"email": "skip:off", "push": "skip:rate_capped"}),
    # invites and messages: push + daily digest
    ("invite.received", {"email": "daily"}, NOON, {"has_push_device": True}, {"email": "digest:daily", "push": "send"}),
    ("message.received", {"email": "daily", "push": False}, NOON, {}, {"email": "digest:daily", "push": "skip:off"}),
    # report ready: weekly email with the summary
    ("report.ready", {"email": "weekly"}, NOON, {}, {"email": "digest:weekly", "push": "skip:off"}),
    # product news: only with marketing consent
    ("system.notice", {"email": "instant"}, NOON, {}, {"email": "send", "push": "skip:off"}),
])
def test_channel_matrix(type_, overrides, local, kw, expected):
    assert decide(n(type_), prefs(**{type_: overrides}), USER, local, **kw) == expected


def test_email_state_overrides_preferences():
    p = prefs(**{"reminder.due": {"email": "instant"}, "system.notice": {"email": "instant"}})
    assert decide(n("reminder.due"), p, {**USER, "email_status": "undeliverable"}, NOON)["email"] == "skip:undeliverable"
    assert decide(n("reminder.due"), p, {**USER, "email_preferences": {"reminders": False}}, NOON)["email"] == "skip:opted_out"
    assert decide(n("system.notice"), p, {**USER, "subscribed_to_news": False}, NOON)["email"] == "skip:opted_out"
    assert decide(n("reminder.due"), p, {**USER, "email_complained_at": dt.datetime(2024, 1, 1)}, NOON)["email"] == "skip:opted_out"
    assert decide(n("security.alert"), p, {**USER, "email_status": "undeliverable"}, NOON)["email"] == "skip:transactional"


@pytest.fixture
def ctx(app, db, user, outbox):
    set_pubsub(app, InProcessPubSub())
    db.users.update_one({"_id": "u1"}, {"$set": {"email": "ann@example.com", "timezone": "Europe/Madrid"}})
    preferences.update(db, "u1", {"types": {"reminder.due": {"email": "instant"}}})
    with app.app_context():
        yield outbox
    set_pubsub(app, None)


def test_route_sends_once_with_unsubscribe_and_verp(db, ctx):
    outbox = ctx
    doc = notify("u1", "reminder.due", "REMINDER_DUE", {"summary": "Call mom"}, db=db)
    assert route(db, doc["_id"], dt.datetime(2024, 5, 10, 10, 0))["email"] == "send"
    assert len(outbox) == 1 and outbox[0]["Subject"] == "You have a CoreSync reminder"
    assert outbox[0]["List-Unsubscribe-Post"] == "List-Unsubscribe=One-Click"
    assert outbox[0].envelope_from.startswith("bounce+u1.")
    route(db, doc["_id"], dt.datetime(2024, 5, 10, 10, 1))                          # idempotent
    assert len(outbox) == 1
    assert db.notifications.find_one({"_id": doc["_id"]})["delivered"]["email_at"]
    assert db.deliveries.find_one({"notification_id": doc["_id"], "channel": "push"})["status"] == "suppressed"


def test_failures_retry_with_backoff_then_dead_letter(db, ctx, monkeypatch):
    from notifications import router

    def broken(db_, notification, user):
        raise ConnectionError("smtp down")
    monkeypatch.setitem(router.SENDERS, "email", broken)
    doc = notify("u1", "reminder.due", "REMINDER_DUE", {"summary": "x"}, db=db)
    now = dt.datetime(2024, 5, 10, 10, 0)
    route(db, doc["_id"], now)
    rec = db.deliveries.find_one({"notification_id": doc["_id"], "channel": "email"})
    assert rec["status"] == "failed" and rec["attempts"] == 1
    for _ in range(10):
        now += dt.timedelta(hours=1)
        run(db, now)
    rec = db.deliveries.find_one({"notification_id": doc["_id"], "channel": "email"})
    assert rec["status"] == "dead" and rec["attempts"] == deliveries.MAX_ATTEMPTS


def test_run_waits_for_the_presence_window_and_skips_what_was_read(db, ctx):
    outbox = ctx
    doc = notify("u1", "reminder.due", "REMINDER_DUE", {"summary": "Read already"}, db=db)
    created = doc["created_at"]
    assert run(db, created + dt.timedelta(seconds=30))["routed"] == 0             # inside the presence window
    db.notifications.update_one({"_id": doc["_id"]}, {"$set": {"read_at": created + dt.timedelta(seconds=40)}})
    assert run(db, created + dt.timedelta(minutes=3))["routed"] == 1
    assert outbox == []                                                            # seen in the app: no email



@freeze_time("2026-05-10 21:30:00")
def test_quiet_hours_defer_email_until_they_end(db, ctx):
    outbox = ctx
    preferences.update(db, "u1", {"quiet_hours": {"start": "22:00", "end": "07:00"}})
    night = notify("u1", "reminder.due", "REMINDER_DUE", {"summary": "Night"}, db=db)   # 23:30 in Madrid
    assert route(db, night["_id"], dt.datetime(2026, 5, 10, 21, 33))["email"] == "defer"
    rec = db.deliveries.find_one({"notification_id": night["_id"], "channel": "email"})
    assert rec["next_attempt_at"] == dt.datetime(2026, 5, 11, 5, 0)                # 07:00 CEST
    run(db, dt.datetime(2026, 5, 11, 4, 59))
    assert outbox == []
    run(db, dt.datetime(2026, 5, 11, 5, 1))
    assert len(outbox) == 1 and outbox[0]["Subject"] == "You have a CoreSync reminder"


def test_job_runs_the_router(db, ctx):
    from jobs import delivery
    assert delivery.route_notifications.fn() == {"routed": 0, "retried": 0}
