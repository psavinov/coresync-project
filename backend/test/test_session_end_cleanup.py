"""SF-002: a session ended from the sessions list or by a password change loses its push devices and event streams,
as on logout (devices/service.py, I-08.10)."""
import base64

import pytest
from helpers import body

BASIC = {"Authorization": "Basic " + base64.b64encode(b"user@example.com:secret123").decode()}
PUSH_TOKEN = "fcm:" + "a" * 150


@pytest.fixture(autouse=True)
def published(app, monkeypatch):
    from notifications import service
    from util.pubsub import InProcessPubSub, set_pubsub
    set_pubsub(app, InProcessPubSub())
    events = []
    real = service.publish_control
    monkeypatch.setattr(service, "publish_control", lambda user_id, event, data=None, **kw: (
        events.append((user_id, event, data)), real(user_id, event, data, **kw))[-1])
    yield events
    set_pubsub(app, None)


def mobile_session(client):
    data = body(client.post("/api/v1/auth/token", headers=BASIC, json={"client": "ios", "grant_type": "password"}))
    return {"Authorization": f"Bearer {data['token']}"}


def phone_and_laptop(client, db):
    phone, laptop = mobile_session(client), mobile_session(client)
    resp = client.post("/users/u1/devices", headers=phone, json={"platform": "ios", "token": PUSH_TOKEN})
    assert resp.status_code == 200
    return db.devices.find_one({})["session_id"], laptop


def test_revoking_a_session_drops_its_devices_and_closes_its_streams(client, db, user, published):
    phone_sid, laptop = phone_and_laptop(client, db)
    resp = client.delete(f"/users/u1/sessions/{phone_sid}", headers=laptop)
    assert resp.status_code == 200 and body(resp) == {"revoked": phone_sid, "current": False}
    assert db.sessions.count_documents({"_id": phone_sid}) == 0
    assert db.devices.count_documents({}) == 0
    assert ("u1", "session.revoked", {"session_id": phone_sid}) in published


def test_revoking_an_unknown_or_foreign_session_is_404_and_changes_nothing(client, db, user, other_user):
    phone_sid, laptop = phone_and_laptop(client, db)
    assert client.delete("/users/u1/sessions/nope", headers=laptop).status_code == 404
    db.sessions.update_one({"_id": phone_sid}, {"$set": {"user_id": "u2"}})
    assert client.delete(f"/users/u1/sessions/{phone_sid}", headers=laptop).status_code == 404
    assert db.sessions.count_documents({"_id": phone_sid}) == 1 and db.devices.count_documents({}) == 1


def test_password_change_ends_other_sessions_with_their_devices(client, db, user, published):
    phone_sid, laptop = phone_and_laptop(client, db)
    resp = client.post("/users/u1/password", headers=laptop,
                       json={"current_password": "secret123", "new_password": "Zebra-Quantum-Lantern-77"})
    assert resp.status_code == 200
    assert db.sessions.count_documents({"user_id": "u1"}) == 1                 # the laptop's own session stays
    assert db.devices.count_documents({}) == 0
    assert ("u1", "session.revoked", {"session_id": phone_sid}) in published
    laptop_sid = db.sessions.find_one({"user_id": "u1"})["_id"]
    assert ("u1", "session.revoked", {"session_id": laptop_sid}) not in published
