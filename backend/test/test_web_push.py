"""Web Push (I-11.15): RFC 8291 encryption, VAPID, browser registration, the router's push channel, texts and links."""
import datetime as dt
import json
import re
from pathlib import Path

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import ec
from prometheus_client import CollectorRegistry

import metrics
from helpers import body

from config import ConfigError, load_config
from notifications import router
from notifications.model import InboxNotification
from util import deliveries
from util.time_util import utcnow
from web_push import crypto, service

NOW = utcnow().replace(hour=12, minute=0, second=0, microsecond=0)      # recent: old notifications expire
ENDPOINT = "https://fcm.googleapis.com/fcm/send/abc123"
FIREFOX = "https://updates.push.services.mozilla.com/wpush/v2/xyz"
# RFC 8291, Appendix A
RFC = {
    "plaintext": b"When I grow up, I want to be a watermelon",
    "as_private": "yfWPiYE-n46HLnH0KqZOF1fJJU3MYrct3AELtAQ-oRw",
    "p256dh": "BCVxsr7N_eNgVRqvHtD0zTZsEc6-VV-JvLexhqUzORcxaOzi6-AYWXvTBHm4bjyPjs7Vd8pZGH6SRpkNtoIAiw4",
    "auth": "BTBZMqHH6r4Tts7J_aSIgg",
    "salt": "DGv6ra1nlYgDCS1FRnbzlw",
    "body": "DGv6ra1nlYgDCS1FRnbzlwAAEABBBP4z9KsN6nGRTbVYI_c7VJSPQTBtkgcy27mlmlMoZIIgDll6e3vCYLocInmYWAmS6TlzAC8wEqKK6PBru3"
            "jl7A_yl95bQpu6cVPTpK4Mqgkf1CXztLVBSt2Ks3oZwbuwXPXLWyouBWLVWGNWQexSgSxsj_Qulcy4a-fN",
}
KEYS = {"p256dh": RFC["p256dh"], "auth": RFC["auth"]}


@pytest.fixture
def vapid(app):
    key = ec.generate_private_key(crypto.CURVE)
    app.config["vapid_private_key"] = crypto.b64encode(key.private_numbers().private_value.to_bytes(32, "big"))
    app.config["vapid_subject"] = "mailto:help@example.com"
    with app.app_context():
        yield key
    app.config.pop("vapid_private_key")
    app.config.pop("vapid_subject")


class PushService:
    """Stands in for the browsers' push services: records requests, answers with the status set per endpoint."""

    def __init__(self):
        self.calls, self.status = [], {}

    def post(self, url, **kwargs):
        self.calls.append((url, kwargs))
        status = self.status.get(url, 201)
        if isinstance(status, Exception):
            raise status
        return type("Response", (), {"status_code": status})()


@pytest.fixture
def push(monkeypatch):
    fake = PushService()
    monkeypatch.setattr(service.requests, "post", fake.post)
    return fake


@pytest.fixture
def registry():
    registry = CollectorRegistry()
    metrics.bind(registry)
    yield registry
    metrics.unbind()


def pushes(registry):
    """`coresync_push_total` as {outcome: count}, without the zeros."""
    return {s.labels["outcome"]: s.value for m in registry.collect() for s in m.samples
            if s.name == "coresync_push_total" and s.value}


def subscribe(client, headers, endpoint=ENDPOINT, **extra):
    return client.post("/users/u1/devices", headers=headers, json={"platform": "web", "token": endpoint, "keys": KEYS, **extra})


def notification(db, type_="reminder.due", code="REMINDER_DUE", params=None, data=None, **extra):
    doc = InboxNotification(user_id="u1", type=type_, data=data or {}, i18n={"code": code, "params": params or {"summary": "Run"}},
                            created_at=NOW, **extra).to_bson()
    db.notifications.insert_one(doc)
    return doc


def test_the_rfc_8291_test_vector():
    out = crypto.encrypt(RFC["plaintext"], RFC["p256dh"], RFC["auth"], salt=crypto.b64decode(RFC["salt"]),
                         sender_key=crypto.load_private_key(RFC["as_private"]))
    assert crypto.b64encode(out) == RFC["body"]


def test_every_message_has_its_own_salt_and_key_and_a_size_limit():
    a, b = (crypto.encrypt(b"hi", **KEYS) for _ in range(2))
    assert a[:16] != b[:16] and a[21:86] != b[21:86]
    with pytest.raises(ValueError):
        crypto.encrypt(b"x" * (crypto.MAX_PLAINTEXT + 1), **KEYS)


def test_vapid_header_is_signed_for_the_push_service(vapid):
    header = crypto.vapid_authorization(ENDPOINT, vapid, "mailto:help@example.com")
    token, key = re.fullmatch(r"vapid t=([^,]+), k=(.+)", header).groups()
    claims = jwt.decode(token, vapid.public_key(), algorithms=["ES256"], audience="https://fcm.googleapis.com")
    assert claims["sub"] == "mailto:help@example.com" and key == service.public_key()
    assert claims["exp"] <= dt.datetime.now(dt.timezone.utc).timestamp() + 24 * 3600


@pytest.mark.parametrize("url,ok", [
    (ENDPOINT, True), (FIREFOX, True), ("https://web.push.apple.com/QAbc", True), ("https://wns2-am3p.notify.windows.com/w/?t=1", True),
    ("http://fcm.googleapis.com/x", False), ("https://fcm.googleapis.com.evil.example/x", False), ("https://evil.example/fcm.googleapis.com", False),
    ("https://fcm.googleapis.com:8443/x", False), ("https://fcm.googleapis.com@169.254.169.254/x", False), ("https://169.254.169.254/", False),
    ("https://user:pw@fcm.googleapis.com/x", False), ("https://notpush.apple.com/x", False), ("https://[bad", False),
    ("https://fcm.googleapis.com:99999/x", False),
])
def test_only_known_push_services(url, ok):
    assert service.is_push_endpoint(url) is ok


def test_off_without_a_key(client, db, headers, app, push):
    assert body(client.get("/push/config")) == {"enabled": False, "public_key": None}
    assert body(subscribe(client, headers))["code"] == "PUSH_UNAVAILABLE"
    db.devices.insert_one({"_id": "d1", "user_id": "u1", "platform": "web", "token": ENDPOINT, "keys": KEYS})
    with app.app_context():
        assert router.route(db, notification(db)["_id"], NOW)["push"] == "skip:no_device"
        with pytest.raises(service.NoSubscription):
            service.send(db, notification(db), {"_id": "u1"})
    assert push.calls == []


def test_a_browser_registers_once_and_its_secrets_stay_in(client, db, headers, vapid):
    assert body(client.get("/push/config")) == {"enabled": True, "public_key": service.public_key()}
    first, again = body(subscribe(client, headers)), body(subscribe(client, headers, locale="es"))
    assert first["_id"] == again["_id"] and first["platform"] == "web" and not {"token", "keys", "vapid_key"} & set(first)
    assert db.devices.find_one({})["keys"] == KEYS
    from util.data_export import _clean
    assert not {"token", "keys"} & set(_clean("devices", db.devices.find_one({})))
    assert client.delete(f"/users/u1/devices/{first['_id']}", headers=headers).status_code == 204
    assert db.devices.count_documents({}) == 0


@pytest.mark.parametrize("payload", [
    {"keys": None}, {"token": "https://evil.example/hook-that-is-long"}, {"platform": "ios"},
    {"keys": {"p256dh": "AAAA", "auth": RFC["auth"]}}, {"keys": {"p256dh": RFC["p256dh"], "auth": "c2hvcnQ"}},
    {"keys": {"p256dh": "не base64", "auth": RFC["auth"]}}, {"keys": {**KEYS, "extra": "x"}},
])
def test_invalid_browser_registrations(client, headers, vapid, payload):
    resp = client.post("/users/u1/devices", headers=headers, json={"platform": "web", "token": ENDPOINT, "keys": KEYS, **payload})
    assert resp.status_code == 400 and body(resp)["code"] == "VALIDATION_ERROR"


def test_the_router_pushes_a_reminder_once(client, db, headers, vapid, push):
    subscribe(client, headers)
    doc = notification(db, priority="high")
    for _ in range(2):
        router.route(db, doc["_id"], NOW)
    (url, sent), = push.calls
    assert url == ENDPOINT and sent["allow_redirects"] is False and sent["timeout"]
    assert sent["headers"]["Content-Encoding"] == "aes128gcm" and sent["headers"]["Urgency"] == "high"
    assert b"Run" not in sent["data"]                                              # only the browser can read it
    record = db.deliveries.find_one({"channel": "push"})
    assert record["status"] == deliveries.SENT and record["provider_id"] == "web:1"
    assert db.notifications.find_one({"_id": doc["_id"]})["delivered"]["push_at"]


def test_turned_off_or_quiet_hours_no_push(client, db, headers, vapid, push):
    subscribe(client, headers)
    client.patch("/users/u1/notification-preferences", headers=headers, json={"types": {"reminder.due": {"push": False}}})
    assert router.route(db, notification(db)["_id"], NOW)["push"] == "skip:off"
    client.patch("/users/u1/notification-preferences", headers=headers,
                 json={"types": {"reminder.due": {"push": True}}, "quiet_hours": {"start": "00:00", "end": "23:59"}})
    assert router.route(db, notification(db)["_id"], NOW)["push"] == "defer"
    assert push.calls == []


@pytest.mark.parametrize("status", [404, 410])
def test_a_gone_browser_is_removed_and_not_retried(client, db, headers, vapid, push, status):
    subscribe(client, headers)
    push.status[ENDPOINT] = status
    router.route(db, notification(db)["_id"], NOW)
    assert db.devices.count_documents({}) == 0
    assert db.deliveries.find_one({"channel": "push"})["last_error"] == "no_device"


def test_a_failing_push_service_is_retried_without_logging_the_endpoint(client, db, headers, vapid, push, caplog):
    subscribe(client, headers)
    push.status[ENDPOINT] = 503
    doc = notification(db)
    router.route(db, doc["_id"], NOW)
    record = db.deliveries.find_one({"channel": "push"})
    assert record["status"] == deliveries.FAILED and "abc123" not in json.dumps(record, default=str) + caplog.text
    push.status[ENDPOINT] = service.requests.ConnectionError(ENDPOINT)
    router.attempt(db, doc, db.users.find_one({"_id": "u1"}), "push", NOW + dt.timedelta(hours=1))
    assert "abc123" not in caplog.text
    push.status.clear()
    router.attempt(db, doc, db.users.find_one({"_id": "u1"}), "push", NOW + dt.timedelta(hours=9))
    assert db.deliveries.find_one({"channel": "push"})["status"] == deliveries.SENT


def test_one_working_browser_is_enough_and_an_old_server_key_is_dropped(client, db, headers, vapid, push):
    subscribe(client, headers)
    subscribe(client, headers, FIREFOX)
    db.devices.insert_one({"_id": "old", "user_id": "u1", "platform": "web", "token": ENDPOINT + "old", "keys": KEYS, "vapid_key": "before"})
    push.status[FIREFOX] = 500
    assert service.send(db, notification(db), db.users.find_one({"_id": "u1"})) == 1
    assert {d["token"] for d in db.devices.find({})} == {ENDPOINT, FIREFOX} and len(push.calls) == 2


@pytest.mark.parametrize("answer, outcome", [
    (201, "sent"), (404, "invalid_token_removed"), (410, "invalid_token_removed"), (429, "rate_limited"), (503, "failed"),
    (service.requests.ConnectionError("down"), "failed"),
])
def test_each_push_is_counted_once_by_outcome(client, db, headers, vapid, push, registry, answer, outcome):
    subscribe(client, headers)
    push.status[ENDPOINT] = answer
    router.route(db, notification(db)["_id"], NOW)
    assert pushes(registry) == {outcome: 1}


def test_every_browser_counts_also_one_with_an_old_server_key(client, db, headers, vapid, push, registry):
    subscribe(client, headers)
    subscribe(client, headers, FIREFOX)
    db.devices.insert_one({"_id": "old", "user_id": "u1", "platform": "web", "token": ENDPOINT + "old", "keys": KEYS, "vapid_key": "before"})
    push.status[FIREFOX] = 500
    service.send(db, notification(db), db.users.find_one({"_id": "u1"}))
    assert pushes(registry) == {"sent": 1, "failed": 1, "invalid_token_removed": 1}


@pytest.mark.parametrize("type_,code,data,path", [
    ("reminder.due", "REMINDER_DUE", {}, "/app"), ("security.alert", "NEW_LOGIN", {}, "/settings/security"),
    ("report.ready", "REPORT_READY", {"report_id": "r1", "trigger": "weekly"}, "/app/report/r1/recap?from=notification"),
    ("report.ready", "REPORT_READY", {"report_id": "r/1"}, "/app/report/r%2F1"), ("report.ready", "REPORT_READY", {}, "/app/report"),
    ("insight.new", "AI_WEEKLY_SUMMARY", {"report_id": "r1"}, "/app/report/r1"), ("system.notice", "ROLE_CHANGED", {}, "/settings/subscription"),
    ("system.notice", "SOCIAL_WARNING", {}, "/settings"), ("invite.received", "INVITE_RECEIVED", {}, "/app/community/invites"),
    ("invite.accepted", "INVITE_ACCEPTED", {}, "/app/community/contacts"),
    ("message.received", "MESSAGE_RECEIVED", {"conversation_id": "c1"}, "/app/community/chat/c1"),
    ("message.received", "MESSAGE_RECEIVED", {}, "/app/community/contacts"),
])
def test_a_tap_opens_the_same_page_as_the_inbox(type_, code, data, path):
    assert service.path_for({"type": type_, "data": data, "i18n": {"code": code}}) == path


def test_texts_are_the_inbox_sentences_in_the_users_language():
    def text(code, params, language="en"):
        return service.text_for({"i18n": {"code": code, "params": params}}, language)
    assert text("REMINDER_DUE", {"summary": "Run\n 5k"}) == "Reminder: Run 5k"
    assert text("REMINDER_DUE", {"summary": "Бег"}, "ru") == "Напоминание: Бег"
    assert text("REMINDER_DUE", {}) == "New notification" and text("NOT_KNOWN", {}, "es") == "Nueva notificación"
    assert text("REMINDER_DUE", {"summary": "x" * 900}).endswith("…")
    locales = Path(__file__).resolve().parents[2] / "frontend/coresync/src/locales"
    if not locales.is_dir():
        pytest.skip("the frontend isn't checked out next to the backend")
    for language, table in service.TEXT.items():
        inbox = json.loads((locales / language / "common.json").read_text(encoding="utf-8"))["inbox"]
        expected = {"GENERIC": inbox["generic"], "MORNING_SUMMARY": "{summary}",
                    **{c: re.sub(r"\{\{(\w+)\}\}", r"{\1}", inbox["codes"][c.lower()]) for c in table if c not in ("GENERIC", "MORNING_SUMMARY")}}
        assert table == expected


def test_key_script_and_config_validation():
    from scripts.vapid_keys import main
    lines = []
    assert main([], out=lines.append) == 0
    private = lines[0].removeprefix("VAPID_PRIVATE_KEY=")
    env = {"DEV_MODE": "1", "VAPID_PRIVATE_KEY": private}
    assert service.public_key(load_config(env)) == lines[1].removeprefix("# public key: ")
    for broken in ({"VAPID_PRIVATE_KEY": "nonsense"}, {"VAPID_SUBJECT": "help@example.com"}):
        with pytest.raises(ConfigError):
            load_config({**env, **broken})


def test_the_contact_for_push_services_has_a_default():
    assert service.subject({"support_email": "help@x.example"}) == "mailto:help@x.example"
    assert service.subject({"app_base_url": "https://x.example"}) == "https://x.example"
