"""users.language (plans/11 I-01.05)."""
from unittest import mock

import pytest

from conftest import insert_user
from controller import user_controller
from helpers import body

SIGNUP = {"date_of_birth": "1990-06-01T00:00:00", "name": "N", "email": "lang@example.com", "password": "s3cure-Pa55word", "agreed_with_terms": True,
          "subscribed_to_news": False, "altcha": "p"}


@pytest.fixture
def human():
    with mock.patch.object(user_controller, "check_human", return_value=None):
        yield


def test_default_is_english_for_existing_users(client, db, headers, user):
    resp = client.patch("/users/u1", headers=headers, json={"name": "Renamed"})
    assert body(resp)["language"] == "en"


@pytest.mark.parametrize("lang", ["en", "ru", "es"])
def test_signup_accepts_language(client, db, human, lang):
    data = body(client.post("/users", json={**SIGNUP, "language": lang}))
    assert data["language"] == lang
    assert db.users.find_one({"_id": data["_id"]})["language"] == lang


def test_signup_without_language_defaults_to_en(client, db, human):
    assert body(client.post("/users", json=SIGNUP))["language"] == "en"


@pytest.mark.parametrize("bad", ["de", "EN", None, 1])
def test_invalid_language_rejected(client, db, human, headers, user, bad):
    assert client.patch("/users/u1", headers=headers, json={"language": bad}).status_code == 400
    if bad is not None:
        assert client.post("/users", json={**SIGNUP, "email": "x@example.com", "language": bad}).status_code == 400


def test_partial_patch_changes_only_language(client, db, headers, user):
    resp = client.patch("/users/u1", headers=headers, json={"language": "ru"})
    assert resp.status_code == 200 and body(resp)["language"] == "ru"
    stored = db.users.find_one({"_id": "u1"})
    assert stored["language"] == "ru" and stored["name"] == "Test User"


def test_language_in_login_and_refresh_payloads(client, db):
    insert_user(db, language="es")
    login = client.post("/auth/login", headers={"Authorization": "Basic dXNlckBleGFtcGxlLmNvbTpzZWNyZXQxMjM="})
    assert login.status_code == 200 and body(login)["language"] == "es"
    refresh = client.post("/auth/refresh", headers={"X-CoreSync-Client": "web"})
    assert refresh.status_code == 200 and body(refresh)["language"] == "es"
