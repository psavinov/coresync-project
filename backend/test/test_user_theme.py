"""users.theme (plans/09 §9.7.5, plans/11 I-09.19)."""
from unittest import mock

import pytest

from conftest import insert_user
from controller import user_controller
from helpers import body

SIGNUP = {"date_of_birth": "1990-06-01T00:00:00", "name": "N", "email": "theme@example.com", "password": "s3cure-Pa55word", "agreed_with_terms": True,
          "subscribed_to_news": False, "altcha": "p"}


@pytest.fixture
def human():
    with mock.patch.object(user_controller, "check_human", return_value=None):
        yield


def test_existing_users_without_the_field_default_to_system(client, db, headers, user):
    assert "theme" not in db.users.find_one({"_id": "u1"})          # no migration: the model default fills it
    resp = client.patch("/users/u1", headers=headers, json={"name": "Renamed"})
    assert body(resp)["theme"] == "system"


def test_signup_defaults_to_system_and_accepts_a_choice(client, db, human):
    assert body(client.post("/users", json=SIGNUP))["theme"] == "system"
    data = body(client.post("/users", json={**SIGNUP, "email": "dark@example.com", "theme": "dark"}))
    assert data["theme"] == "dark"
    assert db.users.find_one({"_id": data["_id"]})["theme"] == "dark"


@pytest.mark.parametrize("bad", ["auto", "Dark", "", None, 1, True])
def test_invalid_theme_rejected(client, db, human, headers, user, bad):
    assert client.patch("/users/u1", headers=headers, json={"theme": bad}).status_code == 400
    if bad is not None:
        assert client.post("/users", json={**SIGNUP, "email": "x@example.com", "theme": bad}).status_code == 400


@pytest.mark.parametrize("theme", ["light", "dark", "system"])
def test_partial_patch_changes_only_theme(client, db, headers, user, theme):
    resp = client.patch("/users/u1", headers=headers, json={"theme": theme})
    assert resp.status_code == 200 and body(resp)["theme"] == theme
    stored = db.users.find_one({"_id": "u1"})
    assert stored["theme"] == theme and stored["name"] == "Test User"


def test_theme_in_login_and_refresh_payloads(client, db):
    insert_user(db, theme="dark")
    login = client.post("/auth/login", headers={"Authorization": "Basic dXNlckBleGFtcGxlLmNvbTpzZWNyZXQxMjM="})
    assert login.status_code == 200 and body(login)["theme"] == "dark"
    refresh = client.post("/auth/refresh", headers={"X-CoreSync-Client": "web"})
    assert refresh.status_code == 200 and body(refresh)["theme"] == "dark"
