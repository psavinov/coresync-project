"""TOTP MFA with recovery codes (I-13.04)."""
import base64
import hashlib
import time
from unittest import mock

import pytest

from auth import mfa, totp
from conftest import auth, insert_user
from helpers import body

pytestmark = pytest.mark.usefixtures("bus")


BASIC = {"Authorization": "Basic " + base64.b64encode(b"user@example.com:secret123").decode()}


def fresh():
    return auth("u1", auth_time=int(time.time()))


def stale():
    return auth("u1", auth_time=int(time.time()) - 3600)


def code_for(secret, offset=0):
    return totp.hotp(secret, totp.step_at() + offset)


def enrol(client):
    setup = client.post("/users/u1/mfa/setup", headers=fresh())
    assert setup.status_code == 200
    secret = body(setup)["secret"]
    resp = client.post("/users/u1/mfa/enable", json={"code": code_for(secret)}, headers=fresh())
    assert resp.status_code == 200
    return secret, body(resp)["recovery_codes"]


def test_enrolment_needs_recent_auth_and_a_valid_code(client, db, user):
    assert client.post("/users/u1/mfa/setup", headers=stale()).get_json()["code"] == "REAUTH_REQUIRED"
    setup = body(client.post("/users/u1/mfa/setup", headers=fresh()))
    assert setup["otpauth_uri"].startswith("otpauth://totp/CoreSync%3Auser%40example.com?secret=" + setup["secret"])
    stored = db.users.find_one({"_id": "u1"})["mfa_pending"]["secret"]
    assert setup["secret"] not in stored                                    # encrypted at rest
    bad = client.post("/users/u1/mfa/enable", json={"code": "000000"}, headers=fresh())
    assert bad.status_code == 400 and bad.get_json()["code"] == "MFA_INVALID"
    ok = client.post("/users/u1/mfa/enable", json={"code": code_for(setup["secret"])}, headers=fresh())
    codes = body(ok)["recovery_codes"]
    assert len(codes) == 10 and len(set(codes)) == 10 and all(len(c) == 14 for c in codes)
    doc = db.users.find_one({"_id": "u1"})
    assert doc["mfa"]["enabled"] and "mfa_pending" not in doc
    assert all(c not in str(doc["mfa"]) for c in codes)                    # only salted hashes stored
    assert body(client.get("/users/u1/mfa", headers=auth("u1")))["recovery_codes_left"] == 10
    assert db.notifications.find_one({"i18n.code": "MFA_ENABLED"})


def test_login_asks_for_the_second_step_and_the_mfa_token_is_not_an_access_token(client, db, user):
    secret, _ = enrol(client)
    first = body(client.post("/auth/login", headers=BASIC))
    assert first["mfa_required"] and "token" not in first and "_id" not in first
    assert client.get("/users/u1/values", headers={"Authorization": f"Bearer {first['mfa_token']}"}).status_code == 401
    wrong = client.post("/auth/mfa", json={"mfa_token": first["mfa_token"], "code": "123456"})
    assert wrong.status_code == 401 and wrong.get_json()["code"] == "MFA_INVALID"
    done = client.post("/auth/mfa", json={"mfa_token": first["mfa_token"], "code": code_for(secret, 1)})
    assert done.status_code == 200 and body(done)["token"] and body(done)["mfa_enabled"] is True
    # The same code can't be used again (replay).
    again = body(client.post("/auth/login", headers=BASIC))
    assert client.post("/auth/mfa", json={"mfa_token": again["mfa_token"], "code": code_for(secret, 1)}).status_code == 401


def test_a_recovery_code_works_once(client, db, user):
    _, codes = enrol(client)
    token = body(client.post("/auth/login", headers=BASIC))["mfa_token"]
    assert client.post("/auth/mfa", json={"mfa_token": token, "recovery_code": codes[0].lower()}).status_code == 200
    token = body(client.post("/auth/login", headers=BASIC))["mfa_token"]
    assert client.post("/auth/mfa", json={"mfa_token": token, "recovery_code": codes[0]}).status_code == 401
    assert client.post("/auth/mfa", json={"mfa_token": token, "recovery_code": codes[1]}).status_code == 200
    assert body(client.get("/users/u1/mfa", headers=auth("u1")))["recovery_codes_left"] == 8
    assert db.notifications.count_documents({"i18n.code": "RECOVERY_CODE_USED"}) == 2


def test_recovery_codes_are_bcrypt_hashes_and_older_ones_still_work(client, db, user):
    _, codes = enrol(client)
    records = db.users.find_one({"_id": "u1"})["mfa"]["recovery"]
    assert all(set(r) == {"hash"} and r["hash"].startswith("$2b$10$") for r in records)
    old = "ABCD-EFGH-JKLM"                                                   # stored before bcrypt: salted SHA-256
    legacy = {"salt": "00ff", "hash": hashlib.sha256(b"00ff:ABCDEFGHJKLM").hexdigest()}
    db.users.update_one({"_id": "u1"}, {"$set": {"mfa.recovery": [legacy, records[0]]}})
    for code, status in ((old, 200), (old, 401), (codes[0], 200), (codes[0], 401)):
        token = body(client.post("/auth/login", headers=BASIC))["mfa_token"]
        assert client.post("/auth/mfa", json={"mfa_token": token, "recovery_code": code}).status_code == status
    assert db.users.find_one({"_id": "u1"})["mfa"]["recovery"] == []


def test_expired_forged_or_revoked_challenges_are_refused(client, db, user):
    enrol(client)
    for token in ("", "nonsense", auth("u1")["Authorization"].split()[1]):   # an access token isn't a challenge
        resp = client.post("/auth/mfa", json={"mfa_token": token, "code": "123456"})
        assert resp.status_code == 401 and resp.get_json()["code"] == "MFA_EXPIRED"
    token = body(client.post("/auth/login", headers=BASIC))["mfa_token"]
    db.users.update_one({"_id": "u1"}, {"$inc": {"token_version": 1}})       # logged out everywhere meanwhile
    assert client.post("/auth/mfa", json={"mfa_token": token, "code": "123456"}).get_json()["code"] == "MFA_EXPIRED"
    with mock.patch.object(mfa, "MFA_TOKEN_MINUTES", -1):
        expired = body(client.post("/auth/login", headers=BASIC))["mfa_token"]
    assert client.post("/auth/mfa", json={"mfa_token": expired, "code": "123456"}).get_json()["code"] == "MFA_EXPIRED"


def test_regenerate_and_disable_need_recent_auth(client, db, user):
    _, old = enrol(client)
    assert client.delete("/users/u1/mfa", headers=stale()).status_code == 401
    new = body(client.post("/users/u1/mfa/recovery-codes", headers=fresh()))["recovery_codes"]
    assert set(new).isdisjoint(old)
    token = body(client.post("/auth/login", headers=BASIC))["mfa_token"]
    assert client.post("/auth/mfa", json={"mfa_token": token, "recovery_code": old[0]}).status_code == 401
    assert client.delete("/users/u1/mfa", headers=fresh()).status_code == 200
    assert "mfa" not in db.users.find_one({"_id": "u1"})
    assert body(client.post("/auth/login", headers=BASIC))["token"]          # plain login again
    assert db.notifications.find_one({"i18n.code": "MFA_DISABLED"})


def test_secrets_survive_a_key_rotation_and_are_re_encrypted_on_use(app, client, db, user):
    secret, _ = enrol(client)
    old_key = app.config["secret_key"]
    before = db.users.find_one({"_id": "u1"})["mfa"]["secret"]
    new_key = "n" * 48
    with mock.patch.dict(app.config, {"mfa_encryption_key": new_key, "mfa_encryption_key_previous": old_key}):
        with app.app_context():
            user_doc = db.users.find_one({"_id": "u1"})
            assert mfa.verify_totp(user_doc, code_for(secret, 1))
            after = db.users.find_one({"_id": "u1"})["mfa"]["secret"]
            assert after != before and mfa.decrypt_secret(after) == (secret, None)


def test_export_shows_status_not_secrets(client, db, user):
    from util.data_export import _clean
    enrol(client)
    cleaned = _clean("users", db.users.find_one({"_id": "u1"}))
    assert cleaned["mfa"]["enabled"] and cleaned["mfa"]["recovery_codes_left"] == 10
    assert "secret" not in cleaned["mfa"] and "recovery" not in cleaned["mfa"]


@pytest.mark.parametrize("method", ["google"])
def test_social_logins_also_ask_for_the_second_step(client, db, method):
    insert_user(db, email_verified=True)
    with mock.patch("auth.auth_controller.id_token.verify_oauth2_token",
                    return_value={"sub": "g-1", "email": "user@example.com", "email_verified": True}):
        db.users.update_one({"_id": "u1"}, {"$set": {"mfa": {"enabled": True, "secret": "x", "recovery": []}}})
        resp = body(client.post("/auth/google", json={"credential": "abc"}))
    assert resp["mfa_required"] and "token" not in resp


def _factor_mails(outbox):
    return [m for m in outbox if "login method" in m["Subject"] or "способ входа" in m["Subject"]]


def test_every_factor_change_emails_the_account_address(client, db, user, outbox):
    """SF-007: MFA on, new recovery codes, a recovery code used and MFA off each email the account address (security
    category: no opt-out), not only the in-app inbox."""
    enrol(client)
    regenerated = body(client.post("/users/u1/mfa/recovery-codes", headers=fresh()))["recovery_codes"]
    token = body(client.post("/auth/login", headers=BASIC))["mfa_token"]
    assert client.post("/auth/mfa", json={"mfa_token": token, "recovery_code": regenerated[0]}).status_code == 200
    assert client.delete("/users/u1/mfa", headers=fresh()).status_code == 200
    mails = _factor_mails(outbox)
    assert all(m["To"] == "user@example.com" for m in mails)
    texts = [m.get_body(("plain",)).get_content() for m in mails]
    expected = ["two-step verification was turned on", "new recovery codes were created",
                "a recovery code was used to log in",
                "two-step verification was turned off"]
    assert len(texts) == len(expected)
    for text, change in zip(texts, expected):
        assert change in text and "/settings/security" in text


def test_factor_change_email_follows_the_account_language(client, db, user, outbox):
    db.users.update_one({"_id": "u1"}, {"$set": {"language": "ru"}})
    enrol(client)
    (mail,) = _factor_mails(outbox)
    assert mail["Subject"] == "В вашем аккаунте CoreSync изменён способ входа"
    assert "включена двухэтапная проверка" in mail.get_body(("plain",)).get_content()


def test_factor_change_email_date_is_in_the_account_language(client, db, user, outbox):
    """B-037: "09 дек. 2026, 14:03 UTC", not "09 Dec 2026"."""
    from freezegun import freeze_time
    db.users.update_one({"_id": "u1"}, {"$set": {"language": "ru"}})
    with freeze_time("2026-12-09 14:03:00"):
        enrol(client)
    (mail,) = _factor_mails(outbox)
    text = mail.get_body(("plain",)).get_content()
    assert "09 дек. 2026, 14:03 UTC" in text and "Dec" not in text


def test_a_failing_factor_email_never_breaks_the_change(client, db, user, monkeypatch):
    from auth import security_alerts
    monkeypatch.setattr(security_alerts, "send_email_later", mock.Mock(side_effect=RuntimeError("smtp down")))
    enrol(client)
    assert db.users.find_one({"_id": "u1"})["mfa"]["enabled"]
    assert db.notifications.find_one({"i18n.code": "MFA_ENABLED"})
