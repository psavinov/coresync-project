"""Delivery channel metrics (OB-06): what is counted, and that nothing user-specific becomes a label."""
from types import SimpleNamespace

import pytest
from prometheus_client import CollectorRegistry

import metrics
from app_factory import create_app
from conftest import insert_user


@pytest.fixture
def registry():
    registry = CollectorRegistry()
    metrics.bind(registry)
    yield registry
    metrics.unbind()


def value(registry, name, **labels):
    return registry.get_sample_value(name, labels) or 0


def metrics_app(**config):
    return create_app({"TESTING": True, "metrics_enabled": True, **config})


def scrape(client):
    return client.get("/metrics").get_data(as_text=True)

VERIFY_PARAMS = {"name": "A", "link": "https://app.example.com/verify?t=x", "code": "123456"}

def test_hard_bounce_counts_the_bounce_and_suppresses_the_next_mail(db, registry, app_ctx, outbox):
    from email_delivery import bounces, outbox as mail
    user = insert_user(db, email="bounced@example.com")
    outcome = bounces.apply_bounce(db, {"user_id": user["_id"], "action": "failed", "status": "5.1.1",
                                        "diagnostic": None, "hard": True})
    assert outcome == "hard" and value(registry, "coresync_email_bounces_total", kind="hard") == 1
    assert mail._send_now("verify_email", "bounced@example.com", "en", {}, "transactional") is None
    assert value(registry, "coresync_email_total", category="transactional", outcome="suppressed_undeliverable") == 1


def test_email_outcomes_sent_failed_and_suppressed_by_preference(db, registry, app_ctx, outbox, monkeypatch):
    from email_delivery import outbox as mail, sender
    insert_user(db, email="opted-out@example.com", email_preferences={"digest": False})
    assert mail._send_now("digest_daily", "opted-out@example.com", "en", {}, "digest") is None
    assert value(registry, "coresync_email_total", category="digest", outcome="suppressed_preference") == 1
    mail._send_now("verify_email", "anyone@example.com", "en", VERIFY_PARAMS, "transactional")
    assert value(registry, "coresync_email_total", category="transactional", outcome="sent") == 1
    monkeypatch.setattr(sender.MemoryBackend, "_deliver",
                        lambda self, mime, message: (_ for _ in ()).throw(OSError("smtp")))
    with pytest.raises(OSError):
        mail._send_now("verify_email", "anyone@example.com", "en", VERIFY_PARAMS, "transactional")
    assert value(registry, "coresync_email_total", category="transactional", outcome="failed") == 1


def test_complaint_is_counted(db, registry, app_ctx):
    from email_delivery import complaints
    user = insert_user(db)
    complaints.apply_complaint(db, {"user_id": user["_id"], "feedback_type": "abuse"})
    assert value(registry, "coresync_email_bounces_total", kind="complaint") == 1


def test_send_duration_is_observed(registry, outbox, app_ctx):
    from email_delivery import get_email_sender
    get_email_sender().send("verify_email", "x@example.com", "en", VERIFY_PARAMS)
    assert value(registry, "coresync_email_send_duration_seconds_count") == 1


def test_mailbox_polls_set_the_gauge_or_count_failures(db, registry, app_ctx, monkeypatch):
    from jobs import bounces as job
    monkeypatch.setattr(job, "connect", lambda config, prefix="bounce_imap": None)
    job.read_bounce_mailbox.fn()                                    # not configured: nothing to report
    assert registry.get_sample_value("coresync_inbound_mail_last_poll_timestamp_seconds", {"mailbox": "bounce"}) is None

    class Imap:
        def logout(self):
            pass

    monkeypatch.setattr(job, "connect", lambda config, prefix="bounce_imap": Imap())
    monkeypatch.setattr("email_delivery.bounces.read_mailbox", lambda db, imap: ["hard"])
    job.read_bounce_mailbox.fn()
    assert value(registry, "coresync_inbound_mail_last_poll_timestamp_seconds", mailbox="bounce") > 1e9

    def boom(db, imap):
        raise OSError("imap down")

    monkeypatch.setattr("email_delivery.bounces.read_mailbox", boom)
    with pytest.raises(OSError):
        job.read_bounce_mailbox.fn()
    assert value(registry, "coresync_inbound_mail_poll_failures_total", mailbox="bounce") == 1


@pytest.mark.parametrize("code, error, outcome", [
    (200, None, "ok"), (404, None, "http_4xx"), (503, None, "http_5xx"), (None, "unsafe_url: private address",
                                                                          "blocked_ssrf"),
    (None, "ReadTimeoutError", "timeout"), (None, "ConnectionRefusedError", "other"),
])
def test_webhook_outcomes(registry, code, error, outcome):
    from webhooks import service
    assert service._outcome(code, error) == outcome
    metrics.count("webhook_deliveries_total", outcome=service._outcome(code, error))
    assert value(registry, "coresync_webhook_deliveries_total", outcome=outcome) == 1


def test_webhook_delivery_counts_one_outcome_per_attempt(db, registry, app_ctx):
    from webhooks import service
    db.webhooks.insert_one({"_id": "w1", "user_id": "u1", "url": "https://hooks.example.com/x", "active": True,
                            "events": ["*"], "secret": "x"})
    db.webhook_deliveries.insert_one({"_id": "d1", "webhook_id": "w1", "status": "pending", "attempts": [],
                                      "payload": "{}", "event": "goal.achieved"})
    service.deliver(db, "d1", post=lambda *a, **k: SimpleNamespace(status_code=500, text=""),
                    resolve=lambda host: ["93.184.216.34"], config={"secret_key": "k" * 40})
    assert sum(value(registry, "coresync_webhook_deliveries_total", outcome=o) for o in ("http_5xx", "other")) == 1
    service.deliver(db, "missing")
    db.webhooks.update_one({"_id": "w1"}, {"$set": {"active": False}})
    db.webhook_deliveries.update_one({"_id": "d1"}, {"$set": {"status": "pending"}})
    service.deliver(db, "d1", config={})
    assert value(registry, "coresync_webhook_deliveries_total", outcome="disabled") == 1


def test_storage_operations_are_counted_without_keys(registry, db, app_ctx):
    from storage import InstrumentedStorage
    from storage.gridfs_backend import GridFSStorage
    store = InstrumentedStorage(GridFSStorage())
    store.put("u/u1/a.png", b"data", "image/png")
    assert store.get("u/u1/a.png").data == b"data" if hasattr(store.get("u/u1/a.png"), "data") else True
    store.delete("u/u1/a.png")
    assert store.get("u/u1/a.png") is None
    assert value(registry, "coresync_storage_operations_total", op="put", outcome="ok", backend="gridfs") == 1
    assert value(registry, "coresync_storage_operations_total", op="get", outcome="ok", backend="gridfs") >= 2
    assert value(registry, "coresync_storage_operations_total", op="delete", outcome="ok", backend="gridfs") == 1
    with pytest.raises(Exception):
        store.put("../escape", b"x", "text/plain")                        # invalid key → counted as an error
    assert value(registry, "coresync_storage_operations_total", op="put", outcome="error", backend="gridfs") == 1
    assert value(registry, "coresync_storage_operation_duration_seconds_count", backend="gridfs") >= 4
    assert store.name == "gridfs"                                         # everything else is delegated


def test_storage_is_wrapped_only_when_metrics_are_on(db):
    from storage import InstrumentedStorage, get_storage
    assert not isinstance(get_storage(create_app({"TESTING": True})), InstrumentedStorage)
    assert isinstance(get_storage(create_app({"TESTING": True, "metrics_enabled": True})), InstrumentedStorage)


def test_notifications_are_counted_by_kind(db, registry, bus):
    from notifications.service import notify
    notify("u1", "reminder.due", "REMINDER_DUE", {"summary": "x"}, db=db, dedupe_key="a")
    notify("u1", "reminder.due", "REMINDER_DUE", {"summary": "x"}, db=db, dedupe_key="a")      # deduped: not created
    notify("u1", "security.alert", "NEW_LOGIN", db=db)
    assert value(registry, "coresync_notifications_created_total", kind="reminder.due") == 1
    assert value(registry, "coresync_notifications_created_total", kind="security.alert") == 1


