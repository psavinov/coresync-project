"""Single-use email tokens (plans/11 I-11.03)."""
import datetime

import pytest
from freezegun import freeze_time

from auth import email_tokens
from auth.email_tokens import consume_token, create_token, revoke_tokens


def test_raw_token_is_never_stored(db):
    raw = create_token("u1", "verify_email", db=db)
    doc = db.email_tokens.find_one({})
    assert raw not in str(doc)
    assert doc["_id"] == email_tokens._hash(raw) and doc["user_id"] == "u1"


def test_single_use(db):
    raw = create_token("u1", "reset_password", data={"x": 1}, db=db)
    doc = consume_token(raw, "reset_password", db=db)
    assert doc["user_id"] == "u1" and doc["data"] == {"x": 1}
    assert consume_token(raw, "reset_password", db=db) is None


def test_wrong_purpose_is_rejected_and_not_consumed(db):
    raw = create_token("u1", "verify_email", db=db)
    assert consume_token(raw, "reset_password", db=db) is None
    assert consume_token(raw, "verify_email", db=db) is not None


@pytest.mark.parametrize("purpose, hours_ok, hours_expired", [("verify_email", 23, 25), ("reset_password", 0.9, 1.1)])
def test_expiry(db, purpose, hours_ok, hours_expired):
    start = datetime.datetime(2026, 1, 1, 12)
    with freeze_time(start):
        ok, expired = create_token("a", purpose, db=db), create_token("b", purpose, db=db)
    with freeze_time(start + datetime.timedelta(hours=hours_ok)):
        assert consume_token(ok, purpose, db=db) is not None
    with freeze_time(start + datetime.timedelta(hours=hours_expired)):
        assert consume_token(expired, purpose, db=db) is None


def test_new_token_invalidates_older_ones(db):
    first = create_token("u1", "verify_email", db=db)
    second = create_token("u1", "verify_email", db=db)
    other_purpose = create_token("u1", "reset_password", db=db)
    assert consume_token(first, "verify_email", db=db) is None
    assert consume_token(second, "verify_email", db=db) is not None
    assert consume_token(other_purpose, "reset_password", db=db) is not None


def test_revoke(db):
    raw = create_token("u1", "reset_password", db=db)
    revoke_tokens("u1", db=db)
    assert consume_token(raw, "reset_password", db=db) is None


@pytest.mark.parametrize("raw", [None, 123, "", "short", "x" * 200])
def test_garbage_input(db, raw):
    assert consume_token(raw, "verify_email", db=db) is None


def test_unknown_purpose(db):
    with pytest.raises(ValueError):
        create_token("u1", "magic", db=db)


def test_ttl_index(db):
    assert db.email_tokens.index_information()["ttl_email_tokens"]["expireAfterSeconds"] == 0


def test_uses_app_db_by_default(app, db):
    with app.app_context():
        raw = create_token("u1", "verify_email")
        assert consume_token(raw, "verify_email")["user_id"] == "u1"
        revoke_tokens("u1", "verify_email")
