"""SF-046: Google sign-in is bound to the Google account (`sub`), not only to the email address it reports."""
import datetime
import importlib
import re
from unittest import mock

from auth import auth_controller
from controller import user_controller
from conftest import auth, insert_user
from db.indexes import GOOGLE_SUB_INDEXES, missing_indexes
from helpers import body

CSRF = {"X-CoreSync-Client": "web"}


def google(sub, email="user@example.com"):
    return mock.patch.object(auth_controller.id_token, "verify_oauth2_token",
                             return_value={"sub": sub, "email": email, "email_verified": True})


def login(client, sub, email="user@example.com"):
    with google(sub, email):
        return client.post("/auth/google", json={"credential": "id-token"})


def test_first_google_login_binds_and_another_google_account_is_refused(client, db, user):
    assert login(client, "g-owner").status_code == 200
    assert db.users.find_one({"_id": "u1"})["google_sub"] == "g-owner"
    assert login(client, "g-owner").status_code == 200

    resp = login(client, "g-new-holder")            # same address, re-issued to someone else
    assert resp.status_code == 401 and body(resp)["code"] == "GOOGLE_ACCOUNT_MISMATCH"
    assert db.users.find_one({"_id": "u1"})["google_sub"] == "g-owner"


def test_a_mismatch_is_logged_as_a_failed_login(client, db, user, caplog):
    login(client, "g-owner")
    with caplog.at_level("WARNING", logger="coresync.security"):
        login(client, "g-new-holder")
    events = [r for r in caplog.records if getattr(r, "event", None) == "login_failed"]
    assert [r.details for r in events] == [{"method": "google", "reason": "google_sub_mismatch"}]


def test_a_token_without_a_subject_is_refused(client, db, user):
    with mock.patch.object(auth_controller.id_token, "verify_oauth2_token",
                           return_value={"email": "user@example.com", "email_verified": True}):
        assert client.post("/auth/google", json={"credential": "x"}).status_code == 401
    assert "google_sub" not in db.users.find_one({"_id": "u1"})


def test_google_signup_stores_the_subject(client, db):
    with mock.patch.object(user_controller, "check_human", return_value=None), mock.patch.object(user_controller.id_token, "verify_oauth2_token",
                                                              return_value={"sub": "g-ada", "email": "ada@example.com",
                                                                            "email_verified": True}):
        resp = client.post("/users", json={"date_of_birth": "1990-06-01T00:00:00", "google_credential": "id-token",
                                           "agreed_with_terms": True, "subscribed_to_news": False, "altcha": "payload"})
    assert resp.status_code == 200
    assert db.users.find_one({"email": "ada@example.com"})["google_sub"] == "g-ada"


def test_reauth_accepts_only_the_bound_google_account(client, db):
    insert_user(db, password="x")
    db.users.update_one({"_id": "u1"}, {"$set": {"password": None, "google_sub": "g-owner"}})
    db.sessions.insert_one({"_id": "s1", "user_id": "u1", "created_at": datetime.datetime.utcnow(),
                            "expires_at": datetime.datetime.utcnow() + datetime.timedelta(days=1)})
    headers = {**auth("u1", sid="s1"), **CSRF}
    with google("g-other"):
        assert client.post("/auth/reauth", json={"credential": "x"}, headers=headers).status_code == 401
    with google("g-owner"):
        assert client.post("/auth/reauth", json={"credential": "x"}, headers=headers).status_code == 200


def test_a_password_reset_lets_the_address_owner_link_another_google_account(client, db, user, outbox):
    db.users.update_one({"_id": "u1"}, {"$set": {"google_sub": "g-old"}})
    client.post("/auth/forgot", json={"email": "user@example.com"})
    token = re.search(r"reset-password\?token=([\w-]+)", outbox[0].get_body(("plain",)).get_content()).group(1)
    assert client.post("/auth/reset", json={"token": token, "password": "brand-New-passphrase-7"}).status_code == 200
    assert "google_sub" not in db.users.find_one({"_id": "u1"})
    assert login(client, "g-new").status_code == 200
    assert db.users.find_one({"_id": "u1"})["google_sub"] == "g-new"


def test_one_google_account_binds_one_coresync_account(client, db, user):
    importlib.import_module("migrations.versions.0062_google_sub").up(db)
    insert_user(db, _id="u2", email="second@example.com")
    assert login(client, "g-shared").status_code == 200
    resp = login(client, "g-shared", "second@example.com")
    assert resp.status_code == 401
    assert "google_sub" not in db.users.find_one({"_id": "u2"})


def test_migration_adds_the_unique_sparse_index_and_is_reversible(db):
    module = importlib.import_module("migrations.versions.0062_google_sub")
    module.up(db)
    module.up(db)
    assert missing_indexes(db, GOOGLE_SUB_INDEXES) == []
    info = db.users.index_information()["uniq_google_sub"]
    assert info["unique"] and info["sparse"]
    module.down(db)
    module.down(db)
    assert missing_indexes(db, GOOGLE_SUB_INDEXES) == GOOGLE_SUB_INDEXES
