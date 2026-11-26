"""Notification producers (I-08.18): each one, end to end."""
import datetime as dt
from unittest import mock

import pytest
from freezegun import freeze_time

from helpers import body
from notifications import producers
from util.pubsub import InProcessPubSub, set_pubsub


@pytest.fixture
def bus(app):
    bus = InProcessPubSub()
    set_pubsub(app, bus)
    yield bus
    set_pubsub(app, None)


def inbox(db, user_id="u1"):
    return list(db.notifications.find({"user_id": user_id}).sort("_id", 1))


@freeze_time("2026-05-31 12:00:00")
def test_report_ready_from_a_weekly_snapshot_not_a_manual_one(app, db, user, bus):
    from report import store
    with app.app_context():
        store.create_snapshot(db, "u1", dt.date(2026, 5, 31), "manual")
        assert inbox(db) == []
        weekly = store.create_snapshot(db, "u1", dt.date(2026, 5, 31), "weekly")
    [n] = inbox(db)
    assert n["type"] == "report.ready" and n["i18n"]["code"] == "REPORT_READY"
    assert n["data"] == {"report_id": weekly["_id"], "trigger": "weekly"}


def test_role_change_notice(app, db, bus):
    with app.app_context():
        producers.role_changed("u1", "free", "advanced", db=db)
    [n] = inbox(db)
    assert n["type"] == "system.notice" and n["i18n"] == {"code": "ROLE_CHANGED", "params": {"old": "free", "new": "advanced"}}


def test_new_login_from_a_new_device(app, client, db, user, bus, outbox):
    from test_security_alerts import FIREFOX_MAC, login
    login(client, "Mozilla/5.0 (X11; Linux x86_64) Chrome/120.0")          # first device: no alert
    assert inbox(db) == []
    login(client, FIREFOX_MAC)
    [n] = inbox(db)
    assert n["type"] == "security.alert" and n["i18n"]["code"] == "NEW_LOGIN" and n["priority"] == "high"
    assert n["i18n"]["params"]["device"] == "Firefox on macOS"


def test_password_change_alert(app, client, db, user, headers, bus, outbox):
    resp = client.post("/users/u1/password", headers=headers,
                       json={"current_password": "secret123", "new_password": "brand-New-passphrase-7"})
    assert resp.status_code == 200, body(resp)
    [n] = inbox(db)
    assert n["type"] == "security.alert" and n["i18n"]["code"] == "PASSWORD_CHANGED"


def test_a_failing_producer_never_breaks_the_caller(app, db):
    with mock.patch("notifications.producers.notify", side_effect=RuntimeError("db down")):
        assert producers.password_changed("u1", db=db) is None
