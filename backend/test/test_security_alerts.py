"""New-device login alerts (plans/11 I-11.05)."""
import base64
from unittest import mock

import pytest

from auth.security_alerts import device_label
from controller import user_controller
from helpers import body

FIREFOX_MAC = "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) Gecko/20100101 Firefox/133.0"
SAFARI_IPHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) Version/18.0 Mobile Safari/604.1"


def login(client, ua, email="user@example.com", password="secret123"):
    creds = base64.b64encode(f"{email}:{password}".encode()).decode()
    return client.post("/auth/login", headers={"Authorization": f"Basic {creds}", "User-Agent": ua})


def test_first_login_is_silent_then_new_device_alerts(client, db, user, outbox):
    assert login(client, FIREFOX_MAC).status_code == 200
    assert outbox == []                                   # first device ever
    login(client, FIREFOX_MAC)
    assert outbox == []                                   # known device
    login(client, SAFARI_IPHONE)
    assert len(outbox) == 1
    mail = outbox[0]
    assert mail["Subject"] == "New login to your CoreSync account"
    text = mail.get_body(("plain",)).get_content()
    assert "Safari on iOS" in text and "/settings/security" in text


def test_failed_login_never_alerts(client, db, user, outbox):
    login(client, FIREFOX_MAC)
    login(client, SAFARI_IPHONE, password="wrong")
    assert outbox == []


def test_signup_device_is_known(client, db, outbox):
    signup = {"date_of_birth": "1990-06-01", "name": "N", "email": "n@example.com", "password": "s3cure-Pa55word", "agreed_with_terms": True,
              "subscribed_to_news": False, "altcha": "p"}
    with mock.patch.object(user_controller, "check_human", return_value=None):
        client.post("/users", json=signup, headers={"User-Agent": FIREFOX_MAC})
    outbox.clear()                                        # the verification email
    assert login(client, FIREFOX_MAC, "n@example.com", "s3cure-Pa55word").status_code == 200
    assert outbox == []
    login(client, SAFARI_IPHONE, "n@example.com", "s3cure-Pa55word")
    assert [m["Subject"] for m in outbox] == ["New login to your CoreSync account"]


def test_refresh_is_not_a_login(client, db, user, outbox):
    login(client, FIREFOX_MAC)
    client.post("/auth/refresh", headers={"X-CoreSync-Client": "web", "User-Agent": SAFARI_IPHONE})
    assert outbox == []


@pytest.mark.parametrize("ua, label", [(FIREFOX_MAC, "Firefox on macOS"), (SAFARI_IPHONE, "Safari on iOS"),
                                       ("", "A browser on an unknown system")])
def test_device_label(ua, label):
    assert device_label(ua) == label


def test_devices_expire(db):
    assert db.login_devices.index_information()["ttl_login_devices"]["expireAfterSeconds"] == 0


def test_response_still_has_token(client, db, user):
    assert "token" in body(login(client, FIREFOX_MAC))
