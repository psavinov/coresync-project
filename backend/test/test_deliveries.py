"""Delivery records (I-11.06)."""
import datetime as dt

import pytest
from pymongo.errors import DuplicateKeyError

from util import deliveries as d

T0 = dt.datetime(2024, 5, 1, 12, 0)


def test_ensure_is_idempotent_and_the_index_rejects_duplicates(db):
    first, created = d.ensure(db, "n1", "email", "u1", T0)
    again, created_again = d.ensure(db, "n1", "email", "u1", T0)
    assert created and not created_again and again["_id"] == first["_id"]
    d.ensure(db, "n1", "push", "u1", T0)                       # another channel is another record
    assert db.deliveries.count_documents({}) == 2
    with pytest.raises(DuplicateKeyError):
        db.deliveries.insert_one({"notification_id": "n1", "channel": "email"})
    with pytest.raises(ValueError):
        d.ensure(db, "n1", "pigeon", "u1")


def test_a_duplicate_attempt_is_a_no_op(db):
    d.ensure(db, "n1", "email", "u1", T0)
    rec = d.begin_attempt(db, "n1", "email", T0)
    assert rec["status"] == "sending" and rec["attempts"] == 1
    assert d.begin_attempt(db, "n1", "email", T0) is None              # in flight
    d.mark_sent(db, "n1", "email", "msg-1", T0)
    assert d.begin_attempt(db, "n1", "email", T0 + dt.timedelta(days=1)) is None   # sent: never again
    sent = db.deliveries.find_one({"notification_id": "n1"})
    assert sent["status"] == "sent" and sent["provider_id"] == "msg-1" and sent["attempts"] == 1


def test_failures_back_off_then_dead_letter(db):
    d.ensure(db, "n1", "email", "u1", T0)
    now = T0
    for attempt in range(1, d.MAX_ATTEMPTS + 1):
        rec = d.begin_attempt(db, "n1", "email", now)
        assert rec["attempts"] == attempt
        rec = d.mark_failed(db, "n1", "email", "SMTP 451", now)
        if attempt < d.MAX_ATTEMPTS:
            wait = d.BACKOFF_BASE * 2 ** (attempt - 1)
            assert rec["status"] == "failed" and rec["next_attempt_at"] == now + wait
            assert d.begin_attempt(db, "n1", "email", now + wait - dt.timedelta(seconds=1)) is None   # backing off
            now += wait
    assert rec["status"] == "dead" and rec["last_error"] == "SMTP 451"
    assert d.begin_attempt(db, "n1", "email", now + dt.timedelta(days=30)) is None
    assert d.mark_failed(db, "missing", "email", "x") is None


def test_an_expired_lease_can_be_retried_and_suppression(db):
    d.ensure(db, "n1", "email", "u1", T0)
    d.begin_attempt(db, "n1", "email", T0)                              # worker died mid-send
    assert d.begin_attempt(db, "n1", "email", T0 + d.LEASE - dt.timedelta(seconds=1)) is None
    assert d.begin_attempt(db, "n1", "email", T0 + d.LEASE + dt.timedelta(seconds=1))["attempts"] == 2
    d.ensure(db, "n2", "push", "u1", T0)
    assert d.mark_suppressed(db, "n2", "push", "preferences")["status"] == "suppressed"
    assert d.begin_attempt(db, "n2", "push", T0) is None
