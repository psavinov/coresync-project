"""Native-app device registration for push (I-15.10)."""
import base64

import pytest
from conftest import auth
from helpers import body

from devices.service import MAX_PER_USER

BASIC = {"Authorization": "Basic " + base64.b64encode(b"user@example.com:secret123").decode()}
TOKEN_A = "fcm:" + "a" * 150
TOKEN_B = "b" * 64


@pytest.fixture(autouse=True)
def bus(app):
    from util.pubsub import InProcessPubSub, set_pubsub
    set_pubsub(app, InProcessPubSub())
    yield
    set_pubsub(app, None)


def mobile_session(client, kind="ios"):
    """Signs in through the native-app endpoint: (bearer headers, refresh token)."""
    data = body(client.post("/api/v1/auth/token", headers=BASIC, json={"client": kind, "grant_type": "password"}))
    return {"Authorization": f"Bearer {data['token']}"}, data["refresh_token"]


def register(client, headers, token=TOKEN_A, **extra):
    return client.post("/users/u1/devices", headers=headers,
                       json={"platform": "android", "token": token, "app_version": "1.4.0", "locale": "ru-RU", **extra})


def test_register_list_update_and_unregister(client, db, user):
    headers, _ = mobile_session(client)
    resp = register(client, headers)
    assert resp.status_code == 200
    device = body(resp)
    assert device["platform"] == "android" and device["locale"] == "ru-RU" and device["this_session"] is True
    assert "token" not in device                                            # never echoed back

    again = body(register(client, headers, app_version="1.5.0", locale="es"))  # same token = same device
    assert again["_id"] == device["_id"] and again["app_version"] == "1.5.0"
    register(client, headers, token=TOKEN_B, platform="ios")
    items = body(client.get("/users/u1/devices", headers=headers))["items"]
    assert sorted(d["platform"] for d in items) == ["android", "ios"]      # most recently seen first (ties: any order)

    assert client.delete(f"/users/u1/devices/{device['_id']}", headers=headers).status_code == 204
    assert client.delete(f"/users/u1/devices/{device['_id']}", headers=headers).status_code == 404
    assert db.devices.count_documents({}) == 1


@pytest.mark.parametrize("payload", [
    {"platform": "web", "token": TOKEN_A}, {"platform": "ios", "token": "short"},
    {"platform": "ios", "token": "has spaces " * 3}, {"platform": "ios", "token": TOKEN_A, "locale": "<script>"},
    {"platform": "ios", "token": TOKEN_A, "extra": 1}, {"platform": "ios"},
])
def test_invalid_registrations(client, headers, payload):
    resp = client.post("/users/u1/devices", headers=headers, json=payload)
    assert resp.status_code == 400 and body(resp)["code"] == "VALIDATION_ERROR"


def test_only_own_devices(client, db, headers, other_user):
    register(client, headers)
    device_id = db.devices.find_one({})["_id"]
    assert client.get("/users/u1/devices", headers=auth("u2")).status_code == 403
    assert client.delete(f"/users/u2/devices/{device_id}", headers=auth("u2")).status_code == 404


def test_a_token_moves_to_the_user_who_registers_it(client, db, headers, other_user):
    register(client, headers)
    client.post("/users/u2/devices", headers=auth("u2"), json={"platform": "android", "token": TOKEN_A})
    assert [d["user_id"] for d in db.devices.find({})] == ["u2"]


def test_the_oldest_devices_are_dropped_above_the_limit(client, db, headers):
    for i in range(MAX_PER_USER + 2):
        register(client, headers, token=f"token-{i:04d}-" + "x" * 20)
    assert db.devices.count_documents({"user_id": "u1"}) == MAX_PER_USER
    assert db.devices.find_one({"token": "token-0000-" + "x" * 20}) is None


def test_ending_the_session_removes_its_devices(client, db, user):
    phone, phone_refresh = mobile_session(client, "ios")
    tablet, _ = mobile_session(client, "android")
    register(client, phone)
    register(client, tablet, token=TOKEN_B)
    client.post("/api/v1/auth/token/revoke", json={"refresh_token": phone_refresh})
    assert [d["token"] for d in db.devices.find({})] == [TOKEN_B]
    client.post("/api/v1/auth/logout-all", headers=tablet)                 # everywhere
    assert db.devices.count_documents({}) == 0


def test_deleting_the_account_removes_devices(client, db, user):
    headers, _ = mobile_session(client)
    register(client, headers)
    resp = client.delete("/users/u1", headers=headers, json={"password": "secret123"})
    assert resp.status_code == 200, body(resp)
    assert db.devices.count_documents({}) == 0


def test_export_leaves_out_the_push_token(db, headers, client):
    register(client, headers)
    from util.data_export import _clean
    assert "token" not in _clean("devices", db.devices.find_one({}))
