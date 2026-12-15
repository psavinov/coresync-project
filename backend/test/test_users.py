from unittest import mock

import jwt
import pytest

import controller.user_controller as user_controller
from conftest import SECRET
from helpers import body, goal_doc, value_doc, action_doc
from util.passwords import verify_password

SIGNUP = {
    "name": "New", "email": "new@example.com", "password": "s3cure-Pa55word", "source": "CORESYNC",
    "date_of_birth": "1990-01-01T00:00:00", "agreed_with_terms": True,
    "subscribed_to_news": False, "altcha": "payload",
}


@pytest.fixture
def captcha_ok():
    with mock.patch.object(user_controller, "check_human", return_value=None) as m:
        yield m


def test_signup_creates_user(client, db, captcha_ok):
    resp = client.post("/users", json=dict(SIGNUP))
    assert resp.status_code == 200
    data = body(resp)
    assert "password" not in data
    stored = db.users.find_one({"email": "new@example.com"})
    assert stored["_id"] == data["_id"]
    assert verify_password("s3cure-Pa55word", stored["password"])
    assert "altcha" not in stored and "website" not in stored
    assert jwt.decode(data["token"], SECRET, algorithms=["HS256"], audience="coresync-api")["sub"] == data["_id"]
    assert captcha_ok.call_args.args[0]["altcha"] == "payload"


def test_signup_generates_distinct_ids(client, db, captcha_ok):
    a = body(client.post("/users", json=dict(SIGNUP)))
    b = body(client.post("/users", json={**SIGNUP, "email": "b@example.com"}))
    assert a["_id"] != b["_id"]


def test_signup_rejects_failed_captcha(client, db):
    with mock.patch.object(user_controller, "check_human", return_value="invalid"):
        resp = client.post("/users", json=dict(SIGNUP))
    assert resp.status_code == 400
    assert db.users.count_documents({}) == 0


def test_signup_rejects_duplicate_email(client, db, captcha_ok, user):
    resp = client.post("/users", json={**SIGNUP, "email": "user@example.com"})
    assert resp.status_code == 400
    assert "already exists" in body(resp)["message"]


def test_signup_duplicate_email_is_case_insensitive(client, db, captcha_ok, user):
    assert client.post("/users", json={**SIGNUP, "email": "USER@example.com"}).status_code == 400


def test_signup_missing_fields_returns_400(client, db, captcha_ok):
    assert client.post("/users", json={"altcha": "x", "email": "a@b.c", "password": "p"}).status_code == 400


def test_signup_rejects_weak_password(client, db, captcha_ok):
    assert client.post("/users", json={**SIGNUP, "password": "1"}).status_code == 400


def test_signup_ignores_client_source(client, db, captcha_ok):
    client.post("/users", json={**SIGNUP, "source": "google"})
    assert db.users.find_one({"email": "new@example.com"})["source"] == "CORESYNC"


# -------------------------------------------------------------------- update

FULL_UPDATE = {"name": "Renamed", "subscribed_to_news": True, "date_of_birth": None,
               "email": "user@example.com", "gender": "other", "age_range": "25-34", "location": "Madrid"}


def test_update_user_full_payload(client, db, headers):
    resp = client.patch("/users/u1", headers=headers, json=FULL_UPDATE)
    assert resp.status_code == 200
    assert body(resp)["name"] == "Renamed"
    assert "location" not in db.users.find_one({"_id": "u1"})          # retired (I-05.19): ignored


def test_update_user_ignores_password_field(client, db, headers, user):
    client.patch("/users/u1", headers=headers, json={**FULL_UPDATE, "password": "hijack"})
    assert db.users.find_one({"_id": "u1"})["password"] == user["password"]


def test_update_user_requires_auth(client, user):
    assert client.patch("/users/u1", json=FULL_UPDATE).status_code == 401


def test_update_other_user_forbidden(client, user, other_user, headers):
    assert client.patch("/users/u2", headers=headers, json=FULL_UPDATE).status_code == 403


def test_update_user_partial_payload(client, headers):
    assert client.patch("/users/u1", headers=headers, json={"name": "Only name"}).status_code == 200


def test_update_user_email_must_stay_unique(client, headers, other_user):
    resp = client.patch("/users/u1", headers=headers, json={**FULL_UPDATE, "email": "other@example.com"})
    assert resp.status_code == 400


# -------------------------------------------------------------------- delete

def test_delete_user_removes_user_and_owned_data(client, db, headers):
    db.values.insert_one(value_doc())
    db.goals.insert_one(goal_doc())
    db.actions.insert_one(action_doc())
    resp = client.delete("/users/u1", headers=headers, json={"password": "secret123"})
    assert resp.status_code == 200
    assert db.users.count_documents({"_id": "u1"}) == 0
    assert db.values.count_documents({"user_id": "u1"}) == 0
    assert db.goals.count_documents({"user_id": "u1"}) == 0
    assert db.actions.count_documents({"user_id": "u1"}) == 0


def test_delete_user_failure_does_not_lose_data(client, db, headers):
    """Real MongoDB rejects the unknown `return_document` option of findAndModify;
    mongomock silently accepts it, so emulate the server behaviour here."""
    db.values.insert_one(value_doc())
    collection_cls = type(db.users)
    original = collection_cls.find_one_and_delete

    def strict_find_one_and_delete(self, filter, *args, **kwargs):
        if "return_document" in kwargs:
            raise RuntimeError("BSON field 'findAndModify.return_document' is an unknown field")
        return original(self, filter, *args, **kwargs)

    with mock.patch.object(collection_cls, "find_one_and_delete", strict_find_one_and_delete):
        try:
            client.delete("/users/u1", headers=headers, json={"password": "secret123"})
        except Exception:
            pass
    user_still_exists = db.users.count_documents({"_id": "u1"}) == 1
    assert not user_still_exists or db.values.count_documents({"user_id": "u1"}) == 1


# ------------------------------------------------------- password policy (I-13.07)

def test_signup_rejects_breached_password(client, db, captcha_ok):
    resp = client.post("/users", json={**SIGNUP, "password": "iloveyou123"})
    assert resp.status_code == 400
    assert "data breaches" in body(resp)["message"] or "easy to guess" in body(resp)["message"]


def test_signup_rejects_password_based_on_email(client, db, captcha_ok):
    resp = client.post("/users", json={**SIGNUP, "email": "marisol.quintero@example.com",
                                       "password": "marisolquintero"})
    assert resp.status_code == 400


# ------------------------------------------------------- Google sign-up (I-04.14)

GOOGLE_SIGNUP = {"date_of_birth": "1990-06-01T00:00:00", "google_credential": "id-token", "agreed_with_terms": True, "subscribed_to_news": False,
                 "altcha": "payload", "email": "spoofed@example.com", "password": "ignored-Pa55word"}


@pytest.fixture
def google_verified():
    with mock.patch.object(user_controller.id_token, "verify_oauth2_token",
                           return_value={"sub": "g-1", "email": "Ada@Example.com", "email_verified": True, "name": "Ada L"}) as verify:
        yield verify


def test_google_signup_needs_no_password_and_trusts_only_the_token(client, db, captcha_ok, google_verified, outbox):
    resp = client.post("/users", json=dict(GOOGLE_SIGNUP))
    assert resp.status_code == 200
    stored = db.users.find_one({"email": "ada@example.com"})
    assert stored["source"] == "google" and stored["email_verified"] is True
    assert stored.get("password") is None            # the client's password is ignored
    assert stored["name"] == "Ada L"
    assert db.users.find_one({"email": "spoofed@example.com"}) is None
    assert google_verified.call_args.args[0] == "id-token"
    assert body(resp)["token"]                       # signed in straight away
    assert outbox == []                              # no verification email: Google verified the address


def test_google_signup_still_requires_terms_and_bot_check(client, db, google_verified):
    with mock.patch.object(user_controller, "check_human", return_value=None):
        assert client.post("/users", json={**GOOGLE_SIGNUP, "agreed_with_terms": False}).status_code == 400
    assert client.post("/users", json={**GOOGLE_SIGNUP, "altcha": ""}).status_code == 400
    assert db.users.count_documents({}) == 0


def test_google_signup_rejects_bad_or_unverified_tokens(client, db, captcha_ok):
    with mock.patch.object(user_controller.id_token, "verify_oauth2_token", side_effect=ValueError("bad")):
        assert client.post("/users", json=dict(GOOGLE_SIGNUP)).status_code == 401
    with mock.patch.object(user_controller.id_token, "verify_oauth2_token",
                           return_value={"sub": "g-1", "email": "x@example.com", "email_verified": False}):
        assert client.post("/users", json=dict(GOOGLE_SIGNUP)).status_code == 401
    assert client.post("/users", json={**GOOGLE_SIGNUP, "google_credential": ""}).status_code == 400
    assert db.users.count_documents({}) == 0


def test_google_signup_with_an_existing_email_is_refused(client, db, captcha_ok, google_verified, user):
    db.users.update_one({"_id": "u1"}, {"$set": {"email": "ada@example.com"}})
    resp = client.post("/users", json=dict(GOOGLE_SIGNUP))
    assert resp.status_code == 400 and "already exists" in body(resp)["message"]
