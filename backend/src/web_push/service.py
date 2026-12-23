"""Web Push (I-11.15): the `push` channel of the delivery router (notifications/router.py) for browsers.

A browser subscription is a `devices` document with `platform: "web"` (devices/service.py): `token` is the push
service's endpoint, `keys {p256dh, auth}` encrypt the message, `vapid_key` is the server key it was made for. It goes
with its session, its account, when the push service says it's gone (404/410), and when the server key changed.

Off until `VAPID_PRIVATE_KEY` is set (`python -m scripts.vapid_keys`). Endpoints come from the client, so only the
known browser push services are ever called (no SSRF), without redirects.
"""
import json
import logging
import re
from pathlib import Path
from urllib.parse import quote, urlsplit

import requests
from flask import current_app

import metrics
from devices import service as devices
from web_push import crypto

log = logging.getLogger(__name__)

# Chrome/Edge/Android, Firefox, Safari, Edge on Windows. A host matches itself or, with a leading dot, its subdomains.
PUSH_HOSTS = ("fcm.googleapis.com", ".push.services.mozilla.com", ".push.apple.com", ".notify.windows.com")
TIMEOUT_SECONDS = 10
TTL_SECONDS = 12 * 3600              # a reminder that waits longer for the device isn't worth showing
MAX_BODY_CHARS = 300
GONE = (404, 410)
TOO_MANY_REQUESTS = 429
TEXT = json.loads((Path(__file__).parent / "text.json").read_text(encoding="utf-8"))   # the inbox's sentences


class NoSubscription(Exception):
    """The user has no browser left to push to; the router records it instead of retrying."""


class PushFailed(Exception):
    pass


def config_key(config=None):
    """The server's private key, or None when Web Push is off."""
    text = (config if config is not None else current_app.config).get("vapid_private_key")
    return crypto.load_private_key(text) if text else None


def public_key(config=None):
    key = config_key(config)
    return crypto.b64encode(crypto.public_bytes(key)) if key else None


def subject(config):
    return config.get("vapid_subject") or (f"mailto:{config['support_email']}" if config.get("support_email")
                                           else config.get("app_base_url") or "https://localhost")


def is_push_endpoint(url):
    """https, a known push service, the default port, no credentials."""
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError:
        return False
    host = (parts.hostname or "").lower()
    known = any(host.endswith(h) if h.startswith(".") else host == h for h in PUSH_HOSTS)
    return parts.scheme == "https" and known and port in (None, 443) and "@" not in parts.netloc


def text_for(notification, language):
    """The inbox sentence for a notification in the user's language; a generic line for a code without one."""
    table = TEXT.get(language) or TEXT["en"]
    i18n = notification.get("i18n") or {}
    try:
        text = table.get(i18n.get("code"), table["GENERIC"]).format(**(i18n.get("params") or {}))
    except (KeyError, IndexError, ValueError):
        text = table["GENERIC"]
    text = re.sub(r"\s+", " ", text).strip()
    return text if len(text) <= MAX_BODY_CHARS else text[:MAX_BODY_CHARS - 1] + "…"


def path_for(notification):
    """The page a tap opens: the same places as the inbox (`linkFor` in InboxPopover.js)."""
    type_, data = notification["type"], notification.get("data") or {}
    if type_ in ("report.ready", "insight.new"):
        if not data.get("report_id"):
            return "/app/report"
        recap = "/recap?from=notification" if type_ == "report.ready" and data.get("trigger") == "weekly" else ""
        return f"/app/report/{quote(str(data['report_id']), safe='')}{recap}"
    if type_ == "message.received" and data.get("conversation_id"):
        return f"/app/community/chat/{quote(str(data['conversation_id']), safe='')}"
    if type_ == "system.notice":
        return "/settings/subscription" if (notification.get("i18n") or {}).get("code") == "ROLE_CHANGED" else "/settings"
    return {"security.alert": "/settings/security", "invite.received": "/app/community/invites",
            "invite.accepted": "/app/community/contacts", "message.received": "/app/community/contacts"}.get(type_, "/app")


def has_subscription(db, user_id, config=None):
    config = config if config is not None else current_app.config
    return bool(config.get("vapid_private_key")) and \
        db[devices.COLLECTION].count_documents({"user_id": user_id, "platform": devices.WEB}, limit=1) > 0


def _count(outcome, amount=1):
    metrics.count("push_total", amount, outcome=outcome)      # OB-06: per browser; no endpoint, no user


def _post(device, body, key, config, urgency, topic):
    return requests.post(device["token"], data=body, timeout=TIMEOUT_SECONDS, allow_redirects=False, headers={
        "Authorization": crypto.vapid_authorization(device["token"], key, subject(config)),
        "Content-Encoding": "aes128gcm", "Content-Type": "application/octet-stream",
        "TTL": str(TTL_SECONDS), "Urgency": urgency, "Topic": topic})


def send(db, notification, user, config=None):
    """Push one notification to every browser of the user. Returns how many accepted it. A browser that failed while
    another accepted isn't retried (the other would show it twice)."""
    config = config if config is not None else current_app.config
    key = config_key(config)
    mine = crypto.b64encode(crypto.public_bytes(key)) if key else None
    payload = json.dumps({"id": notification["_id"], "title": "CoreSync", "body": text_for(notification, user.get("language")),
                          "url": path_for(notification)}, ensure_ascii=False).encode()
    urgency = "high" if notification.get("priority") == "high" else "normal"
    sent, failures, gone = 0, [], []
    for device in (db[devices.COLLECTION].find({"user_id": user["_id"], "platform": devices.WEB}) if key else ()):
        if device.get("vapid_key") != mine or not is_push_endpoint(device["token"]):
            gone.append(device["_id"])          # made for an earlier server key: the browser subscribes again on its next visit
            continue
        try:
            body = crypto.encrypt(payload, device["keys"]["p256dh"], device["keys"]["auth"])
            status = _post(device, body, key, config, urgency, notification["_id"]).status_code
        except requests.RequestException as exc:
            failures.append(type(exc).__name__)
            _count("failed")
            continue
        if status in GONE:
            gone.append(device["_id"])
        elif 200 <= status < 300:
            sent += 1
            _count("sent")
        else:
            failures.append(f"HTTP {status}")
            _count("rate_limited" if status == TOO_MANY_REQUESTS else "failed")
    if gone:
        db[devices.COLLECTION].delete_many({"_id": {"$in": gone}})
        _count("invalid_token_removed", len(gone))
    if not sent:
        if failures:
            raise PushFailed(", ".join(failures))        # never the endpoint: it is a capability URL
        raise NoSubscription()
    return sent
