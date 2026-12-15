"""BR-15: support view of an account (no content) and safe fixes, each with an audited reason."""
import pytest

from conftest import auth, insert_user, make_admin

API = "/api/v1/admin"


@pytest.fixture
def admin(db):
    return make_admin(db)


def _audit(db, action):
    return list(db.audit_log.find({"action": action}))


def test_lookup_needs_a_reason_and_shows_state_not_content(client, db, admin):
    insert_user(db, user_id="t1", email="tester@example.com", email_verified=False, invite_code="FAMILY",
                cohorts=["beta"], mfa={"enabled": True})
    db.values.insert_one({"_id": "v1", "user_id": "t1", "name": "Secret value"})
    assert client.get(f"{API}/accounts?email=tester@example.com", headers=admin).status_code == 400
    assert client.get(f"{API}/accounts?email=nobody@example.com&reason=T-12", headers=admin).status_code == 404
    res = client.get(f"{API}/accounts?email=TESTER@example.com&reason=ticket T-12", headers=admin)
    assert res.status_code == 200
    body = res.get_json()
    assert body["id"] == "t1" and body["email"]["verified"] is False and body["invite_code"] == "FAMILY"
    assert body["sign_in"]["password"] is True and body["sign_in"]["two_step"]["enabled"] is True
    assert body["cohorts"] == ["beta"] and "social" in body["flags"] and body["plan"]
    assert "Secret value" not in res.get_data(as_text=True)
    [entry] = _audit(db, "account.lookup")
    assert entry["target_id"] == "t1" and entry["after"]["reason"] == "ticket T-12"


def test_non_staff_cannot_look_up(client, db):
    insert_user(db, user_id="t1", email="tester@example.com")
    assert client.get(f"{API}/accounts?email=tester@example.com&reason=x123",
                      headers=auth("t1")).status_code == 403


def test_resend_verification_only_while_unconfirmed(client, db, admin, outbox):
    insert_user(db, user_id="t1", email="tester@example.com", email_verified=False)
    insert_user(db, user_id="t2", email="ok@example.com", email_verified=True, handle_lc="t2")
    url = f"{API}/users/t1/verification-email"
    assert client.post(url, headers=admin, json={}).status_code == 400
    assert client.post(url, headers=admin, json={"reason": "T-3 no email"}).get_json() == {"sent": True}
    assert any("tester@example.com" in str(m) for m in outbox)
    assert client.post(f"{API}/users/t2/verification-email", headers=admin,
                       json={"reason": "T-3"}).status_code == 409
    assert _audit(db, "account.verification_resent")[0]["after"]["reason"] == "T-3 no email"


def test_reset_two_step_ends_sessions_and_is_audited(client, db, admin):
    insert_user(db, user_id="t1", email="tester@example.com", mfa={"enabled": True, "secret": "x"}, token_version=2)
    db.sessions.insert_one({"_id": "s1", "user_id": "t1"})
    url = f"{API}/users/t1/mfa"
    assert client.delete(url, headers=admin).status_code == 400
    res = client.delete(f"{url}?reason=T-9 lost phone, identity checked", headers=admin).get_json()
    assert res == {"two_step": False, "sessions_ended": 1}
    user = db.users.find_one({"_id": "t1"})
    assert "mfa" not in user and user["token_version"] == 3
    assert db.sessions.count_documents({"user_id": "t1"}) == 0
    assert _audit(db, "account.mfa_reset")[0]["after"]["sessions"] == 1
    assert client.delete(f"{url}?reason=again", headers=admin).status_code == 409
    assert client.delete(f"{API}/users/admin/mfa?reason=mine", headers=admin).status_code == 409


def test_lookup_never_stores_the_email_in_the_audit_log(client, db, admin):
    """SF-043: the generic `admin.call` entry keeps the query string, minus personal parameters."""
    insert_user(db, user_id="t1", email="tester@example.com")
    client.get(f"{API}/accounts?email=tester@example.com&reason=ticket T-12", headers=admin)
    client.get(f"{API}/accounts?email=nobody@example.com&reason=ticket T-13", headers=admin)
    assert "example.com" not in str(list(db.audit_log.find({}, {"_id": 0})))
    calls = [e for e in _audit(db, "admin.call") if e["target_id"].endswith("/accounts")]
    assert len(calls) == 2 and all(e["after"]["args"]["email"] == "[redacted]" for e in calls)
    assert calls[0]["after"]["args"]["reason"] == "ticket T-12"


def test_migration_redacts_emails_already_in_the_audit_log(db):
    import importlib
    migration = importlib.import_module("migrations.versions.0061_redact_audit_emails")
    db.audit_log.insert_many([
        {"_id": 1, "action": "admin.call", "after": {"args": {"email": "a@example.com", "reason": "T-1"}}},
        {"_id": 2, "action": "admin.call", "after": None},
        {"_id": 3, "action": "role.update", "after": {"args": {"email": "kept-elsewhere"}}},
    ])
    migration.up(db)
    migration.up(db)
    assert db.audit_log.find_one({"_id": 1})["after"]["args"] == {"email": "[redacted]", "reason": "T-1"}
    assert db.audit_log.find_one({"_id": 2})["after"] is None
    assert db.audit_log.find_one({"_id": 3})["after"]["args"]["email"] == "kept-elsewhere"
