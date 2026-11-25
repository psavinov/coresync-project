from unittest import mock

import bcrypt
import jwt
import pytest

import controller.user_controller as user_controller
from conftest import SECRET
from helpers import body, goal_doc, value_doc, action_doc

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
    assert bcrypt.checkpw(b"s3cure-Pa55word", stored["password"].encode())
    assert "altcha" not in stored and "website" not in stored
    assert jwt.decode(data["token"], SECRET, algorithms=["HS256"])["sub"] == data["_id"]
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
    assert db.users.find_one({"_id": "u1"})["location"] == "Madrid"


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
    resp = client.delete("/users/u1", headers=headers)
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
            client.delete("/users/u1", headers=headers)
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
