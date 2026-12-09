"""Outgoing webhooks (I-15.13): endpoints, events, HMAC signatures, retries, delivery log, Premium gate."""
import datetime as dt
import hashlib
import hmac
import json

import pytest
from conftest import auth, default_role
from helpers import body

from util.time_util import local_now, resolve_timezone
from webhooks import service

PUBLIC = {"hooks.example.com": {"93.184.216.34"}, "v6.example.com": {"2606:2800:220:1:248:1893:25c8:1946"}}
PRIVATE = {"internal.example": {"10.0.0.5"}, "rebind.example": {"93.184.216.34", "127.0.0.1"}}
URL = "https://hooks.example.com/coresync"


class Sent:
    """A fake HTTP client: answers with the queued status codes and records each request."""

    def __init__(self, *codes):
        self.codes, self.calls = list(codes) or [200], []

    def __call__(self, url, body, headers, address=None):
        self.calls.append({"url": url, "body": body, "headers": headers, "address": address})
        code = self.codes.pop(0) if len(self.codes) > 1 else self.codes[0]
        return type("Response", (), {"status_code": code, "text": "ok" if code < 300 else "nope"})()


@pytest.fixture(autouse=True)
def premium(db, monkeypatch):
    default_role(db, "premium")
    monkeypatch.setattr(service, "_resolve", lambda host: (PUBLIC | PRIVATE).get(host) or set())


@pytest.fixture
def plan(db, user):
    db.values.insert_one({"_id": "v1", "user_id": "u1", "title": "Health", "weight": 3, "color": "#00aa00"})
    db.goals.insert_one({"_id": "g1", "user_id": "u1", "value_id": "v1", "title": "Run 5k", "weight": 3,
                         "achieved": False})
    db.actions.insert_one({"_id": "a1", "user_id": "u1", "value_id": "v1", "goal_id": "g1", "summary": "Evening run",
                           "repeat": True, "repeat_rule": "daily", "start_date": dt.datetime(2026, 1, 1)})
    return db


def create(client, headers, url=URL, events=("action.completed", "goal.achieved", "report.ready")):
    return client.post("/users/u1/webhooks", headers=headers, json={"url": url, "events": list(events)})


def today(user):
    from app_factory import create_app
    with create_app({"TESTING": True}).app_context():
        return local_now(resolve_timezone(user)).date().isoformat()


def deliveries(db):
    return list(db[service.DELIVERIES].find({}))


def test_create_list_and_secret_shown_once(client, db, headers):
    resp = create(client, headers)
    assert resp.status_code == 201
    hook = body(resp)
    assert hook["secret"].startswith("whsec_") and hook["active"] is True
    stored = db.webhooks.find_one({})
    assert stored["secret"].startswith("enc1.") and hook["secret"] not in json.dumps(stored, default=str)
    items = body(client.get("/users/u1/webhooks", headers=headers))["items"]
    assert len(items) == 1 and "secret" not in items[0]
    from util.data_export import _clean
    assert "secret" not in _clean("webhooks", stored)


@pytest.mark.parametrize("url", ["http://hooks.example.com/x", "https://user:pw@hooks.example.com/x",
                                 "https://internal.example/x", "https://rebind.example/x", "https://127.0.0.1/x",
                                 "https://[::1]/x", "https://unknown.example/x", "ftp://hooks.example.com/x"])
def test_unsafe_urls_are_refused(client, headers, url):
    resp = create(client, headers, url=url)
    assert resp.status_code == 400 and body(resp)["code"] == "WEBHOOK_URL_NOT_ALLOWED"


def test_ipv6_public_hosts_are_fine(client, headers):
    assert create(client, headers, url="https://v6.example.com/hook").status_code == 201


def test_validation_and_limit(client, headers):
    assert create(client, headers, events=["action.deleted"]).status_code == 400
    assert create(client, headers, events=[]).status_code == 400
    for _ in range(service.MAX_PER_USER):
        assert create(client, headers).status_code == 201
    resp = create(client, headers)
    assert resp.status_code == 400 and body(resp)["code"] == "WEBHOOK_LIMIT"


def test_premium_only(client, db, headers):
    default_role(db, "free")
    resp = create(client, headers)
    assert resp.status_code == 403 and body(resp)["code"] == "FEATURE_NOT_AVAILABLE"


def test_events_are_queued_once_per_natural_key(client, db, plan, user, headers):
    create(client, headers)
    day = today(user)
    for _ in range(2):                                                         # repeated check-in
        client.post("/users/u1/actions/a1/logs", headers=headers, json={"date": day, "status": "done"})
    client.post("/users/u1/actions/a1/logs", headers=headers, json={"date": day, "status": "skipped"})
    assert [d["event"] for d in deliveries(db)] == ["action.completed"]
    payload = json.loads(deliveries(db)[0]["payload"])
    assert payload["data"] == {"action_id": "a1", "goal_id": "g1", "value_id": "v1", "summary": "Evening run",
                               "date": day}

    client.patch("/users/u1/goals/g1", headers=headers, json={"achieved": True})
    client.patch("/users/u1/goals/g1", headers=headers, json={"achieved": True})   # already achieved: nothing new
    from report import store
    with client.application.app_context():
        snap = store.create_snapshot(db, "u1", dt.date.fromisoformat(day))
    events = sorted(d["event"] for d in deliveries(db))
    assert events == ["action.completed", "goal.achieved", "report.ready"]
    report = next(json.loads(d["payload"]) for d in deliveries(db) if d["event"] == "report.ready")
    assert report["data"]["report_id"] == snap["_id"]


def test_only_subscribed_events_and_entitled_users(client, db, plan, user, headers):
    create(client, headers, events=["goal.achieved"])
    client.post("/users/u1/actions/a1/logs", headers=headers, json={"date": today(user), "status": "done"})
    assert deliveries(db) == []
    default_role(db, "free")                                                    # downgraded
    client.patch("/users/u1/goals/g1", headers=headers, json={"achieved": True})
    assert deliveries(db) == []


def test_signature_matches_the_documented_algorithm(client, db, plan, user, headers, app):
    secret = body(create(client, headers))["secret"]
    client.post("/users/u1/actions/a1/logs", headers=headers, json={"date": today(user), "status": "done"})
    sent = Sent(200)
    with app.app_context():
        assert service.deliver(db, deliveries(db)[0]["_id"], post=sent) == "delivered"
    request = sent.calls[0]
    header = request["headers"]["CoreSync-Signature"]
    # docs/api/webhooks.md: t=<unix>,v1=hex(HMAC-SHA256(secret, "<t>." + raw body))
    t = header.split(",")[0].removeprefix("t=")
    expected = hmac.new(secret.encode(), f"{t}.".encode() + request["body"], hashlib.sha256).hexdigest()
    assert header == f"t={t},v1={expected}"
    assert request["headers"]["CoreSync-Event"] == "action.completed"
    assert json.loads(request["body"])["id"] == request["headers"]["CoreSync-Delivery"]
    assert service.verify(secret, header, request["body"], now=int(t) + 10)
    assert not service.verify(secret, header, request["body"] + b" ", now=int(t))          # tampered
    assert not service.verify(secret, header, request["body"], now=int(t) + 301)           # replayed late
    assert not service.verify("whsec_other", header, request["body"], now=int(t))


def test_retries_then_failure_and_the_log(client, db, plan, user, headers, app):
    hook = body(create(client, headers))
    client.post("/users/u1/actions/a1/logs", headers=headers, json={"date": today(user), "status": "done"})
    delivery_id = deliveries(db)[0]["_id"]
    now = dt.datetime(2026, 12, 5, 12)
    sent = Sent(500)
    with app.app_context():
        assert service.deliver(db, delivery_id, now=now, post=sent) == "pending"
        doc = db[service.DELIVERIES].find_one({"_id": delivery_id})
        assert doc["next_attempt_at"] == now + dt.timedelta(minutes=1)
        assert service.due(db, now=now) == [] and service.due(db, now=now + dt.timedelta(minutes=1)) == [delivery_id]
        for delay in service.RETRY_DELAYS:
            now += delay
            status = service.deliver(db, delivery_id, now=now, post=sent)
    assert status == "failed" and len(sent.calls) == service.MAX_ATTEMPTS
    log = body(client.get(f"/users/u1/webhooks/{hook['_id']}/deliveries", headers=headers))["items"][0]
    assert log["status"] == "failed" and [a["status_code"] for a in log["attempts"]] == [500] * service.MAX_ATTEMPTS
    assert log["payload"]["event"] == "action.completed"
    assert db.webhooks.find_one({})["consecutive_failures"] == 1

    resp = client.post(f"/users/u1/webhooks/{hook['_id']}/deliveries/{delivery_id}/redeliver", headers=headers)
    assert resp.status_code == 202 and body(resp)["status"] == "pending"
    with app.app_context():
        assert service.deliver(db, delivery_id, post=Sent(204)) == "delivered"
    assert db.webhooks.find_one({})["consecutive_failures"] == 0


def test_gone_and_repeated_failures_disable_the_endpoint(client, db, app, headers):
    hook = body(create(client, headers))
    doc = db.webhooks.find_one({})
    with app.app_context():
        first = service.queue_delivery(db, doc, "goal.achieved", {}, "g1")
        assert service.deliver(db, first, post=Sent(410)) == "failed"
    assert db.webhooks.find_one({})["disabled_reason"] == "gone"
    assert body(client.get("/users/u1/webhooks", headers=headers))["items"][0]["active"] is False

    resp = client.patch(f"/users/u1/webhooks/{hook['_id']}", headers=headers, json={"active": True})
    assert body(resp)["active"] is True
    db.webhooks.update_one({}, {"$set": {"consecutive_failures": service.DISABLE_AFTER - 1}})
    with app.app_context():
        last = service.queue_delivery(db, db.webhooks.find_one({}), "goal.achieved", {}, "g2")
        db[service.DELIVERIES].update_one({"_id": last}, {"$set": {"attempts": [{}] * (service.MAX_ATTEMPTS - 1)}})
        assert service.deliver(db, last, post=Sent(503)) == "failed"
    assert db.webhooks.find_one({})["disabled_reason"] == "failing"
    with app.app_context():                                                 # disabled → queued ones are cancelled
        more = service.queue_delivery(db, db.webhooks.find_one({}), "goal.achieved", {}, "g3")
        assert service.deliver(db, more, post=Sent(200)) == "cancelled"


def test_a_host_that_turns_private_is_not_called(client, db, app, headers, monkeypatch):
    create(client, headers)
    doc = db.webhooks.find_one({})
    monkeypatch.setattr(service, "_resolve", lambda host: {"192.168.1.10"})      # DNS changed after saving
    sent = Sent(200)
    with app.app_context():
        delivery_id = service.queue_delivery(db, doc, "goal.achieved", {}, "g1")
        assert service.deliver(db, delivery_id, post=sent) == "failed"
    assert sent.calls == [] and deliveries(db)[0]["attempts"][0]["error"].startswith("unsafe_url")


def test_ping_rotate_and_delete(client, db, headers, monkeypatch, other_user):
    hook = body(create(client, headers))
    sent = Sent(200)
    monkeypatch.setattr(service, "_post", sent)
    resp = client.post(f"/users/u1/webhooks/{hook['_id']}/test", headers=headers)
    assert body(resp)["status"] == "delivered" and body(resp)["event"] == "ping"
    new = body(client.post(f"/users/u1/webhooks/{hook['_id']}/secret", headers=headers))["secret"]
    assert new != hook["secret"] and service.unseal(db.webhooks.find_one({}), client.application.config) == new
    assert client.get(f"/users/u2/webhooks/{hook['_id']}/deliveries", headers=auth("u2")).status_code == 404
    assert client.delete(f"/users/u1/webhooks/{hook['_id']}", headers=headers).status_code == 204
    assert db.webhooks.count_documents({}) == 0 and db[service.DELIVERIES].count_documents({}) == 0


def test_webhooks_go_with_the_account():
    from util.account_deletion import OWNED_BY_USER_ID
    assert {"webhooks", "webhook_deliveries"} <= set(OWNED_BY_USER_ID)


def test_http_only_in_dev_mode():
    import config as config_module
    with pytest.raises(config_module.ConfigError, match="WEBHOOKS_ALLOW_HTTP"):
        config_module._validate({"dev_mode": False, "webhooks_allow_http": True, "secret_key": "x" * 40})


# --- SF-011: no second DNS lookup between the check and the connect ----------------------------------------------

def test_delivery_connects_to_the_address_that_passed_the_check(client, db, app, headers, monkeypatch):
    """A rebinding host answers public to the check and private afterwards: the request still goes to the public
    address the check approved, and the host is resolved only once."""
    create(client, headers)
    answers = iter([{"93.184.216.34"}, {"10.0.0.5"}, {"127.0.0.1"}])
    lookups = []
    monkeypatch.setattr(service, "_resolve", lambda host: lookups.append(host) or next(answers))
    sent = Sent(200)
    with app.app_context():
        delivery_id = service.queue_delivery(db, db.webhooks.find_one({}), "goal.achieved", {}, "g1")
        assert service.deliver(db, delivery_id, post=sent) == "delivered"
    assert lookups == ["hooks.example.com"] and sent.calls[0]["address"] == "93.184.216.34"


def test_check_url_returns_the_checked_addresses_ipv4_first():
    resolve = {"dual.example.com": {"2606:2800:220:1:248:1893:25c8:1946", "93.184.216.34"}}.get
    assert service.check_url("https://dual.example.com/x", resolve=resolve) == [
        "93.184.216.34", "2606:2800:220:1:248:1893:25c8:1946"]


def test_post_uses_the_given_address_and_keeps_the_host_name(monkeypatch):
    """The real transport: it connects to the pinned IP, never resolves the URL's host, and sends its Host header."""
    import socket
    import threading
    from http.server import BaseHTTPRequestHandler, HTTPServer

    seen = {}

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            seen.update(path=self.path, host=self.headers["Host"],
                        body=self.rfile.read(int(self.headers["Content-Length"])))
            self.send_response(202)
            self.end_headers()
            self.wfile.write(b"accepted")

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    port = server.server_address[1]
    threading.Thread(target=server.handle_request, daemon=True).start()
    real = socket.getaddrinfo

    def guarded(host, *args, **kwargs):
        assert host != "rebind.example", "the webhook host must not be resolved again"
        return real(host, *args, **kwargs)

    monkeypatch.setattr(socket, "getaddrinfo", guarded)
    try:
        response = service._post(f"http://rebind.example:{port}/hook?x=1", b'{"a":1}',
                                 {"Content-Type": "application/json"}, address="127.0.0.1")
    finally:
        server.server_close()
    assert response.status_code == 202 and response.text == "accepted"
    assert seen == {"path": "/hook?x=1", "host": f"rebind.example:{port}", "body": b'{"a":1}'}


# --- SF-025: rotating WEBHOOK_ENCRYPTION_KEY keeps every endpoint signing ----------------------------------------

def test_rotating_the_webhook_key_keeps_deliveries_signed(db):
    from scripts import rotate_webhook_key
    from util.field_crypto import DecryptionError
    old, new = "o" * 40, "n" * 40
    before = {"secret_key": "s" * 40, "webhook_encryption_key": old}
    during = {"secret_key": "s" * 40, "webhook_encryption_key": new, "webhook_encryption_key_previous": old}
    after = {"secret_key": "s" * 40, "webhook_encryption_key": new}
    docs = [service.create(db, "u1", URL, ["goal.achieved"], config=before) for _ in range(2)]

    assert [service.unseal(d, during) for d, _ in docs] == [s for _, s in docs]     # old rows readable mid-rotation
    lines = []
    assert rotate_webhook_key.main([], db=db, config=during, out=lines.append) == 0
    assert "re-wrapped 2, already current 0" in lines[0]
    stored = list(db.webhooks.find({}))
    assert sorted(service.unseal(d, after) for d in stored) == sorted(s for _, s in docs)   # old key removed
    with pytest.raises(DecryptionError):
        service.unseal(stored[0], before)                                           # really under the new key

    # Receivers keep their secret: a signature made after the rotation verifies with what they were given.
    header = service.sign(service.unseal(stored[0], after), 1_800_000_000, b"{}")
    assert any(service.verify(s, header, b"{}", now=1_800_000_000) for _, s in docs)
    lines.clear()
    rotate_webhook_key.main([], db=db, config=after, out=lines.append)
    assert "re-wrapped 0, already current 2" in lines[0]                            # idempotent
