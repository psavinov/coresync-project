"""Disposable-email blocklist (I-13.09)."""
from unittest import mock

import pytest

from controller import user_controller
from helpers import body
from test_email_verification import SIGNUP
from util import email_domains


@pytest.fixture
def captcha_ok():
    with mock.patch.object(user_controller, "check_human", return_value=None):
        yield


def test_known_disposable_domains_and_their_subdomains_are_detected():
    assert email_domains.is_disposable("x@mailinator.com")
    assert email_domains.is_disposable("x@team.MAILINATOR.com.")
    for real in ("ada@gmail.com", "ada@yandex.ru", "ada@proton.me", "ada@mail.ru", "", None, "no-at-sign"):
        assert not email_domains.is_disposable(real), real
    assert len(email_domains.load()) > 1000
    assert email_domains.load("/does/not/exist") == frozenset()


def test_signup_with_a_disposable_address_is_rejected(client, db, captcha_ok):
    resp = client.post("/users", json={**SIGNUP, "email": "throwaway@mailinator.com"})
    assert resp.status_code == 400 and body(resp)["code"] == "DISPOSABLE_EMAIL"
    assert "email" in body(resp)["fields"] and db.users.count_documents({}) == 0


def test_changing_to_a_disposable_address_is_rejected(client, db, headers):
    resp = client.patch("/users/u1", headers=headers, json={"email": "new@guerrillamail.com"})
    assert resp.status_code == 400 and body(resp)["code"] == "DISPOSABLE_EMAIL"
    assert db.users.find_one({"_id": "u1"})["email"] == "user@example.com"
