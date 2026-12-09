"""Passkeys / WebAuthn (I-13.20): registration and sign-in ceremonies against a software authenticator."""
import base64
import hashlib
import json
import os
import time

import cbor2
import jwt
import pytest
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec

from auth import passkeys
from conftest import SECRET, auth, insert_user

ORIGIN = "http://localhost:3000"
RP_ID = "localhost"
UP, UV, BE, BS, AT = 0x01, 0x04, 0x08, 0x10, 0x40


def b64(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def unb64(text):
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


class SoftAuthenticator:
    """A platform authenticator in software: one P-256 discoverable credential, `none` attestation."""

    def __init__(self, rp_id=RP_ID, origin=ORIGIN, flags=UP | UV | BE | BS):
        self.key = ec.generate_private_key(ec.SECP256R1())
        self.credential_id = os.urandom(16)
        self.rp_id, self.origin, self.flags = rp_id, origin, flags
        self.sign_count = 0
        self.user_handle = None

    def _cose(self):
        numbers = self.key.public_key().public_numbers()
        return cbor2.dumps({1: 2, 3: -7, -1: 1, -2: numbers.x.to_bytes(32, "big"), -3: numbers.y.to_bytes(32, "big")})

    def _client_data(self, kind, challenge):
        return json.dumps({"type": kind, "challenge": challenge, "origin": self.origin, "crossOrigin": False}).encode()

    def create(self, options):
        self.user_handle = options["user"]["id"]
        rp_hash = hashlib.sha256(self.rp_id.encode()).digest()
        auth_data = (rp_hash + bytes([self.flags | AT]) + self.sign_count.to_bytes(4, "big") + bytes(16)
                     + len(self.credential_id).to_bytes(2, "big") + self.credential_id + self._cose())
        attestation = cbor2.dumps({"fmt": "none", "attStmt": {}, "authData": auth_data})
        return {"id": b64(self.credential_id), "rawId": b64(self.credential_id), "type": "public-key",
                "response": {"clientDataJSON": b64(self._client_data("webauthn.create", options["challenge"])),
                             "attestationObject": b64(attestation), "transports": ["internal", "hybrid"]},
                "clientExtensionResults": {}, "authenticatorAttachment": "platform"}

    def get(self, options, sign_count=None, origin=None, flags=None):
        self.sign_count = self.sign_count if sign_count is None else sign_count
        rp_hash = hashlib.sha256(self.rp_id.encode()).digest()
        auth_data = rp_hash + bytes([self.flags if flags is None else flags]) + self.sign_count.to_bytes(4, "big")
        client_data = json.dumps({"type": "webauthn.get", "challenge": options["challenge"],
                                  "origin": origin or self.origin, "crossOrigin": False}).encode()
        signature = self.key.sign(auth_data + hashlib.sha256(client_data).digest(), ec.ECDSA(hashes.SHA256()))
        return {"id": b64(self.credential_id), "rawId": b64(self.credential_id), "type": "public-key",
                "response": {"clientDataJSON": b64(client_data), "authenticatorData": b64(auth_data),
                             "signature": b64(signature), "userHandle": self.user_handle},
                "clientExtensionResults": {}, "authenticatorAttachment": "platform"}


@pytest.fixture(autouse=True)
def relying_party(app, monkeypatch):
    monkeypatch.setitem(app.config, "app_base_url", ORIGIN)
    monkeypatch.setitem(app.config, "webauthn_origins", None)
    monkeypatch.setitem(app.config, "webauthn_rp_id", None)


@pytest.fixture
def ann(db):
    insert_user(db, user_id="u1", email="ann@example.com", name="Ann")
    return auth("u1")


def enroll(client, headers, authenticator, name="MacBook"):
    start = client.post("/users/u1/passkeys/options", headers=headers).get_json()
    return client.post("/users/u1/passkeys", headers=headers,
                       json={"state": start["state"], "credential": authenticator.create(start["options"]), "name": name})


def sign_in(client, authenticator, **kwargs):
    start = client.post("/auth/passkey/options").get_json()
    return client.post("/auth/passkey", json={"state": start["state"], "credential": authenticator.get(start["options"], **kwargs)})


def test_relying_party_comes_from_the_app_url(app):
    assert passkeys.origins({"app_base_url": "https://app.coresync.me/"}) == ["https://app.coresync.me"]
    assert passkeys.rp_id({"app_base_url": "https://app.coresync.me"}) == "app.coresync.me"
    config = {"webauthn_origins": "https://a.example, http://localhost:3100", "webauthn_rp_id": "example"}
    assert passkeys.origins(config) == ["https://a.example", "http://localhost:3100"]
    assert passkeys.rp_id(config) == "example"


def test_registration_options_need_a_recent_login(client, db, ann):
    stale = auth("u1", auth_time=int(time.time()) - 3600)
    assert client.post("/users/u1/passkeys/options", headers=stale).get_json()["code"] == "REAUTH_REQUIRED"
    options = client.post("/users/u1/passkeys/options", headers=ann).get_json()["options"]
    assert options["rp"] == {"name": "CoreSync", "id": "localhost"}
    assert options["authenticatorSelection"]["residentKey"] == "required"
    assert options["authenticatorSelection"]["userVerification"] == "required"
    handle = unb64(options["user"]["id"])
    assert len(handle) == 32 and b"u1" not in handle                       # random, not the user id
    assert bytes(db.users.find_one({"_id": "u1"})["passkey_handle"]) == handle
    again = client.post("/users/u1/passkeys/options", headers=ann).get_json()["options"]
    assert again["user"]["id"] == options["user"]["id"]                   # stable per account


def test_enrol_sign_in_rename_and_remove(client, db, ann):
    authenticator = SoftAuthenticator()
    res = enroll(client, ann, authenticator)
    assert res.status_code == 201
    created = res.get_json()
    assert created["name"] == "MacBook" and created["synced"] is True and created["last_used_at"] is None
    stored = db.passkeys.find_one({"_id": created["id"]})
    assert bytes(stored["credential_id"]) == authenticator.credential_id and stored["transports"] == ["internal", "hybrid"]
    assert db.notifications.find_one({"user_id": "u1", "i18n.code": "PASSKEY_ADDED"})
    assert db.webauthn_challenges.count_documents({}) == 0                # used up

    # The same authenticator can't be registered twice; it is listed in excludeCredentials.
    options = client.post("/users/u1/passkeys/options", headers=ann).get_json()["options"]
    assert options["excludeCredentials"][0]["id"] == b64(authenticator.credential_id)

    login = sign_in(client, authenticator, sign_count=1)
    assert login.status_code == 200
    body = login.get_json()
    claims = jwt.decode(body["token"], SECRET, algorithms=["HS256"], audience="coresync-api")
    assert claims["sub"] == "u1" and claims.get("mfa") is True             # passkey + UV = multi-factor
    session = db.sessions.find_one({"user_id": "u1"})
    assert session["mfa_at"] is not None
    assert db.passkeys.find_one({"_id": created["id"]})["sign_count"] == 1

    listed = client.get("/users/u1/passkeys", headers=ann).get_json()["items"]
    assert [p["id"] for p in listed] == [created["id"]] and listed[0]["last_used_at"]
    renamed = client.patch(f"/users/u1/passkeys/{created['id']}", headers=ann, json={"name": "  Work   laptop "})
    assert renamed.get_json()["name"] == "Work laptop"
    assert client.patch(f"/users/u1/passkeys/{created['id']}", headers=ann, json={"name": ""}).status_code == 400

    stale = auth("u1", auth_time=int(time.time()) - 3600)
    assert client.delete(f"/users/u1/passkeys/{created['id']}", headers=stale).status_code == 401
    assert client.delete(f"/users/u1/passkeys/{created['id']}", headers=ann).status_code == 204
    assert db.notifications.find_one({"user_id": "u1", "i18n.code": "PASSKEY_REMOVED"})
    assert sign_in(client, authenticator, sign_count=2).get_json()["code"] == "PASSKEY_INVALID"


def test_adding_and_removing_a_passkey_emails_the_account_address(client, db, ann, outbox):
    """SF-007: a stolen session can't quietly add its own passkey."""
    authenticator = SoftAuthenticator()
    created = enroll(client, ann, authenticator).get_json()
    assert client.delete(f"/users/u1/passkeys/{created['id']}", headers=ann).status_code == 204
    mails = [m for m in outbox if "sign-in method" in m["Subject"]]
    assert [m["To"] for m in mails] == ["ann@example.com", "ann@example.com"]
    texts = [m.get_body(("plain",)).get_content() for m in mails]
    assert "a passkey was added" in texts[0] and "a passkey was removed" in texts[1]
    assert all("Hi Ann," in t for t in texts)


def test_passkey_skips_the_totp_step(client, db, ann):
    authenticator = SoftAuthenticator()
    enroll(client, ann, authenticator)
    db.users.update_one({"_id": "u1"}, {"$set": {"mfa": {"enabled": True}}})
    assert "token" in sign_in(client, authenticator).get_json()


def test_challenges_work_once_and_belong_to_their_ceremony(client, db, ann):
    authenticator = SoftAuthenticator()
    start = client.post("/users/u1/passkeys/options", headers=ann).get_json()
    credential = authenticator.create(start["options"])
    assert client.post("/users/u1/passkeys", headers=ann, json={"state": start["state"], "credential": credential}
                       ).status_code == 201
    replay = client.post("/users/u1/passkeys", headers=ann, json={"state": start["state"], "credential": credential})
    assert replay.get_json()["code"] == "PASSKEY_EXPIRED"

    login = client.post("/auth/passkey/options").get_json()
    signed = authenticator.get(login["options"], sign_count=5)
    assert client.post("/auth/passkey", json={"state": login["state"], "credential": signed}).status_code == 200
    assert client.post("/auth/passkey", json={"state": login["state"], "credential": signed}
                       ).get_json()["code"] == "PASSKEY_EXPIRED"
    # A sign-in challenge can't finish a registration (and the other way round).
    other = client.post("/auth/passkey/options").get_json()
    assert client.post("/users/u1/passkeys", headers=ann, json={"state": other["state"], "credential": credential}
                       ).get_json()["code"] == "PASSKEY_EXPIRED"


def test_expired_challenge(client, db, ann):
    import datetime
    start = client.post("/auth/passkey/options").get_json()
    db.webauthn_challenges.update_one({"_id": start["state"]}, {"$set": {
        "expires_at": datetime.datetime.utcnow() - datetime.timedelta(seconds=1)}})
    assert client.post("/auth/passkey", json={"state": start["state"], "credential": {}}
                       ).get_json()["code"] == "PASSKEY_EXPIRED"


@pytest.mark.parametrize("tamper", ["origin", "no_uv", "counter", "signature", "unknown", "handle"])
def test_sign_in_rejects_bad_assertions(client, db, ann, tamper):
    authenticator = SoftAuthenticator()
    enroll(client, ann, authenticator)
    sign_in(client, authenticator, sign_count=10)
    start = client.post("/auth/passkey/options").get_json()
    kwargs = {"sign_count": 11}
    if tamper == "origin":
        kwargs["origin"] = "https://evil.example"
    elif tamper == "no_uv":
        kwargs["flags"] = UP
    elif tamper == "counter":
        kwargs["sign_count"] = 3                                          # went backwards: a cloned key
    credential = authenticator.get(start["options"], **kwargs)
    if tamper == "signature":
        credential["response"]["signature"] = b64(b"\x30\x06\x02\x01\x01\x02\x01\x01")
    elif tamper == "unknown":
        credential["rawId"] = credential["id"] = b64(os.urandom(16))
    elif tamper == "handle":
        credential["response"]["userHandle"] = b64(os.urandom(32))
    res = client.post("/auth/passkey", json={"state": start["state"], "credential": credential})
    assert res.status_code == 401 and res.get_json()["code"] == "PASSKEY_INVALID"


def test_registration_rejects_wrong_origin_and_rp(client, db, ann):
    for authenticator in (SoftAuthenticator(origin="https://evil.example"), SoftAuthenticator(rp_id="evil.example"),
                          SoftAuthenticator(flags=UP)):
        res = enroll(client, ann, authenticator)
        assert res.status_code == 400 and res.get_json()["code"] == "PASSKEY_INVALID"
    assert db.passkeys.count_documents({}) == 0


def test_limit_and_other_users(client, db, ann, monkeypatch):
    monkeypatch.setattr(passkeys, "MAX_PASSKEYS", 1)
    assert enroll(client, ann, SoftAuthenticator()).status_code == 201
    assert client.post("/users/u1/passkeys/options", headers=ann).get_json()["code"] == "PASSKEY_LIMIT"
    insert_user(db, user_id="u2", email="bob@example.com")
    pid = db.passkeys.find_one()["_id"]
    assert client.get("/users/u1/passkeys", headers=auth("u2")).status_code == 403
    assert client.delete(f"/users/u2/passkeys/{pid}", headers=auth("u2")).status_code == 404
    assert client.patch(f"/users/u2/passkeys/{pid}", headers=auth("u2"), json={"name": "x"}).status_code == 404


def test_passkeys_are_erased_with_the_account():
    from util.account_deletion import OWNED_BY_USER_ID
    assert {"passkeys", "webauthn_challenges"} <= set(OWNED_BY_USER_ID)
