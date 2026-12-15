"""BR-19: invite-only sign-up during the private beta."""
from unittest import mock

import pytest

import controller.user_controller as user_controller
from auth import beta_invites
from config import ConfigError, load_config
from helpers import body

SIGNUP = {"name": "New", "email": "new@example.com", "password": "s3cure-Pa55word",
          "date_of_birth": "1990-01-01T00:00:00", "agreed_with_terms": True, "subscribed_to_news": False, "altcha": "payload"}


@pytest.fixture(autouse=True)
def captcha_ok():
    with mock.patch.object(user_controller, "check_human", return_value=None):
        yield


@pytest.fixture
def invite_only(app):
    app.config["signup_invite_codes"] = "FAMILY:2, friends-1:1"
    yield
    app.config["signup_invite_codes"] = None


def signup(client, email, **extra):
    return client.post("/users", json={**SIGNUP, "email": email, **extra})


def test_open_signup_by_default(client, db):
    assert body(client.get("/signup/options")) == {"invite_required": False}
    resp = signup(client, "a@example.com")
    assert resp.status_code == 200, body(resp)
    assert "invite_code" not in db.users.find_one({"email": "a@example.com"})


def test_invite_only_needs_a_valid_code_and_counts_its_places(client, db, invite_only):
    assert body(client.get("/signup/options")) == {"invite_required": True}
    resp = signup(client, "a@example.com")
    assert resp.status_code == 403 and body(resp)["code"] == "INVITE_REQUIRED"
    resp = signup(client, "a@example.com", invite_code="NOPE1")
    assert resp.status_code == 400 and body(resp)["code"] == "INVITE_INVALID"
    assert body(resp)["fields"]
    assert signup(client, "a@example.com", invite_code=" family ").status_code == 200   # trimmed, any case
    assert db.users.find_one({"email": "a@example.com"})["invite_code"] == "FAMILY"
    assert signup(client, "b@example.com", invite_code="FAMILY").status_code == 200
    resp = signup(client, "c@example.com", invite_code="FAMILY")                       # used up
    assert resp.status_code == 400 and body(resp)["code"] == "INVITE_INVALID"
    assert signup(client, "c@example.com", invite_code="FRIENDS-1").status_code == 200
    assert db.users.count_documents({}) == 3
    assert beta_invites.usage(db, {"signup_invite_codes": "FAMILY:2,FRIENDS-1:1"}) == {
        "FAMILY": {"limit": 2, "used": 2}, "FRIENDS-1": {"limit": 1, "used": 1}}


def test_a_failed_signup_gives_the_place_back(client, db, invite_only):
    assert signup(client, "a@example.com", invite_code="FRIENDS-1").status_code == 200
    db.signup_invites.update_one({"_id": "FRIENDS-1"}, {"$set": {"used": 0}})
    resp = signup(client, "A@example.com", invite_code="FRIENDS-1")                    # the email is taken
    assert body(resp)["code"] == "EMAIL_TAKEN"
    assert db.signup_invites.find_one({"_id": "FRIENDS-1"})["used"] == 0


def test_other_checks_come_before_the_code_is_used(client, db, invite_only):
    resp = signup(client, "a@example.com", invite_code="FRIENDS-1", agreed_with_terms=False)
    assert body(resp)["code"] == "TERMS_REQUIRED"
    assert db.signup_invites.find_one({"_id": "FRIENDS-1"}) is None


@pytest.mark.parametrize("raw", ["FAMILY", "FA:3", "FAMILY:x", "FAMILY:3,BAD CODE:2"])
def test_malformed_codes_stop_the_api_at_start(raw):
    with pytest.raises(ConfigError):
        load_config({"DEV_MODE": "true", "SIGNUP_INVITE_CODES": raw})


def test_parse_codes():
    assert beta_invites.parse_codes(" family:20 , Friends_2:5,") == {"FAMILY": 20, "FRIENDS_2": 5}
    assert beta_invites.parse_codes(None) == {}
