"""Outgoing webhooks (I-15.13, plans/15 §15.3): signed HTTP callbacks to the user's own endpoints (Premium).

Events: `action.completed` (a check-in marked done), `goal.achieved`, `report.ready`, and `ping` (the test button).

* **Endpoints** (`webhooks`): up to MAX_PER_USER per user; `https` only (plain `http` only with
  `webhooks_allow_http`, for local development), no credentials in the URL, and the host must resolve to public
  addresses only (checked when saved and again before every delivery, and the delivery connects to the address
  that passed that check: SF-011; redirects aren't followed). The signing
  secret (`whsec_…`) is shown once and stored encrypted (field_crypto, AAD `webhook:<id>`).
* **Deliveries** (`webhook_deliveries`, the delivery log, kept 30 days): one per endpoint and event; the id is
  derived from the event's natural key (`action.completed` → action + day), so a repeated check-in or a retried
  request never sends twice. Attempts at once, then after 1 min, 5 min, 30 min, 2 h, 6 h and 24 h (RETRY_DELAYS);
  each attempt is logged with its status code, error and duration. 2xx = delivered; 410 Gone disables the endpoint;
  after DISABLE_AFTER deliveries in a row fail for good, the endpoint is disabled too.
* **Signature**: `CoreSync-Signature: t=<unix seconds>,v1=<hex HMAC-SHA256(secret, "<t>.<raw body>")>`; receivers
  should reject timestamps older than 5 minutes (docs/api/webhooks.md has the algorithm and code).
* **Entitlement**: `integrations.webhooks` (Premium). Checked when creating/enabling endpoints and when emitting,
  so a downgraded account stops sending (its endpoints stay, inactive in effect, until it upgrades again).
"""
import datetime as dt
import hashlib
import hmac
import ipaddress
import json
import logging
import secrets
import socket
import time
from urllib.parse import urlsplit

import metrics
from db.model.base import new_id
from util.field_crypto import Keyring
from util.time_util import utcnow

log = logging.getLogger(__name__)

COLLECTION = "webhooks"
DELIVERIES = "webhook_deliveries"
EVENTS = ("action.completed", "goal.achieved", "report.ready")
TEST_EVENT = "ping"
FEATURE = "integrations.webhooks"
MAX_PER_USER = 5
RETRY_DELAYS = (dt.timedelta(minutes=1), dt.timedelta(minutes=5), dt.timedelta(minutes=30), dt.timedelta(hours=2),
                dt.timedelta(hours=6), dt.timedelta(hours=24))
MAX_ATTEMPTS = len(RETRY_DELAYS) + 1
DISABLE_AFTER = 10
LOG_DAYS = 30
TIMEOUT_SECONDS = 10
SIGNATURE_HEADER = "CoreSync-Signature"
TOLERANCE_SECONDS = 300
USER_AGENT = "CoreSync-Webhooks/1"
RESPONSE_EXCERPT = 300


class UnsafeURL(ValueError):
    pass


# --- secrets ------------------------------------------------------------------------------------------------------

def keyring(config=None):
    if config is None:
        from flask import current_app
        config = current_app.config
    # SF-025: the previous webhook key keeps decrypting while `scripts.rotate_webhook_key` re-wraps the secrets.
    return Keyring([config.get("webhook_encryption_key") or config.get("secret_key"),
                    config.get("webhook_encryption_key_previous"), config.get("secret_key_previous"),
                    config.get("secret_key")], "webhooks")


def rewrap_secrets(db, ring=None):
    """Re-wrap every stored signing secret under the current key. Returns {"rewrapped": n, "current": m}.
    Raises DecryptionError (with nothing half-done for that row) if a secret can't be read with the configured keys."""
    ring = ring or keyring()
    counts = {"rewrapped": 0, "current": 0}
    for doc in db[COLLECTION].find({}, {"secret": 1}):
        token = ring.rewrap(doc["secret"], f"webhook:{doc['_id']}")
        if token is None:
            counts["current"] += 1
            continue
        db[COLLECTION].update_one({"_id": doc["_id"], "secret": doc["secret"]}, {"$set": {"secret": token}})
        counts["rewrapped"] += 1
    return counts


def new_secret():
    return "whsec_" + secrets.token_urlsafe(32)


def seal(webhook_id, secret, config=None):
    return keyring(config).encrypt(secret, f"webhook:{webhook_id}")


def unseal(doc, config=None):
    return keyring(config).decrypt(doc["secret"], f"webhook:{doc['_id']}")


# --- signatures ---------------------------------------------------------------------------------------------------

def sign(secret, timestamp, body):
    """The `CoreSync-Signature` header value for a raw body (bytes or str)."""
    raw = body if isinstance(body, bytes) else body.encode("utf-8")
    digest = hmac.new(secret.encode("utf-8"), f"{int(timestamp)}.".encode() + raw, hashlib.sha256).hexdigest()
    return f"t={int(timestamp)},v1={digest}"


def verify(secret, header, body, now=None, tolerance=TOLERANCE_SECONDS):
    """Receiver-side check (documented; also used by tests): True for a fresh, matching signature."""
    try:
        parts = dict(item.split("=", 1) for item in header.split(","))
        timestamp = int(parts["t"])
    except (ValueError, KeyError, AttributeError):
        return False
    if abs((now if now is not None else time.time()) - timestamp) > tolerance:
        return False
    expected = sign(secret, timestamp, body).split("v1=", 1)[1]
    return any(hmac.compare_digest(expected, v) for k, v in
               (item.split("=", 1) for item in header.split(",")) if k == "v1")


# --- URL safety ---------------------------------------------------------------------------------------------------

def _resolve(host):
    return {info[4][0] for info in socket.getaddrinfo(host, None)}


def check_url(url, allow_http=False, resolve=None):
    """Raise UnsafeURL unless `url` is a public https URL (no credentials, no private / local addresses).

    Returns the checked addresses (IPv4 first): delivery connects to one of these, never to a fresh lookup (SF-011)."""
    try:
        parts = urlsplit(url)
    except ValueError:
        raise UnsafeURL("not a valid URL") from None
    if parts.scheme != "https" and not (allow_http and parts.scheme == "http"):
        raise UnsafeURL("must use https")
    if parts.username or parts.password:
        raise UnsafeURL("must not contain credentials")
    host = parts.hostname
    if not host:
        raise UnsafeURL("needs a host")
    try:
        addresses = (resolve or _resolve)(host)
    except (OSError, UnicodeError):
        raise UnsafeURL("host can't be resolved") from None
    for address in addresses or ():
        ip = ipaddress.ip_address(address.split("%", 1)[0])
        if not ip.is_global or ip.is_multicast:
            raise UnsafeURL("must point to a public address")
    if not addresses:
        raise UnsafeURL("host can't be resolved")
    return sorted({a.split("%", 1)[0] for a in addresses}, key=lambda a: (ipaddress.ip_address(a).version, a))


# --- endpoints ----------------------------------------------------------------------------------------------------

def public(doc):
    out = {k: v for k, v in doc.items() if k != "secret"}
    out["active"] = bool(doc.get("active", True)) and not doc.get("disabled_reason")
    return out


def create(db, user_id, url, events, description=None, config=None, now=None):
    """(doc, plain secret). The secret is returned only here and by rotate_secret()."""
    now = now or utcnow()
    webhook_id, secret = new_id(), new_secret()
    doc = {"_id": webhook_id, "user_id": user_id, "url": url, "events": sorted(set(events)),
           "description": description, "active": True, "disabled_reason": None, "consecutive_failures": 0,
           "secret": seal(webhook_id, secret, config), "created_at": now, "updated_at": now,
           "last_delivery_at": None, "last_success_at": None}
    db[COLLECTION].insert_one(doc)
    return doc, secret


def rotate_secret(db, doc, config=None):
    secret = new_secret()
    db[COLLECTION].update_one({"_id": doc["_id"]}, {"$set": {"secret": seal(doc["_id"], secret, config),
                                                             "updated_at": utcnow()}})
    return secret


def drop_user(db, user_id):
    db[COLLECTION].delete_many({"user_id": user_id})
    db[DELIVERIES].delete_many({"user_id": user_id})


# --- emitting -----------------------------------------------------------------------------------------------------

def _entitled(db, user_id):
    from rbac.service import entitlements
    try:
        return entitlements(user_id, db=db).enabled(FEATURE)
    except Exception:          # no role data (bare scripts): never send
        log.exception("webhooks: entitlement check failed for %s", user_id)
        return False


def _delivery_id(webhook_id, event, natural_key):
    return hashlib.sha256(f"{webhook_id}|{event}|{natural_key}".encode()).hexdigest()[:32]


def queue_delivery(db, webhook, event, data, natural_key=None, now=None):
    """Insert the pending delivery (once per endpoint, event and natural key). Returns its id, or None if it
    already existed."""
    now = now or utcnow()
    delivery_id = _delivery_id(webhook["_id"], event, natural_key or new_id())
    payload = {"id": delivery_id, "event": event, "created_at": now.replace(microsecond=0).isoformat() + "Z",
               "data": data}
    doc = {"_id": delivery_id, "webhook_id": webhook["_id"], "user_id": webhook["user_id"], "event": event,
           "payload": json.dumps(payload, ensure_ascii=False, separators=(",", ":"), default=str),
           "status": "pending", "attempts": [], "next_attempt_at": now, "created_at": now,
           "expires_at": now + dt.timedelta(days=LOG_DAYS)}
    try:
        db[DELIVERIES].insert_one(doc)
    except Exception as exc:
        if "duplicate" in str(exc).lower() or "E11000" in str(exc):
            return None
        raise
    return delivery_id


def emit(db, user_id, event, data, natural_key):
    """Queue `event` for every active endpoint of the user that subscribed to it. Never raises (callers are
    request handlers whose own work already succeeded). Returns the queued delivery ids."""
    try:
        hooks = list(db[COLLECTION].find({"user_id": user_id, "events": event, "active": True,
                                          "disabled_reason": None}))
        if not hooks or not _entitled(db, user_id):
            return []
        ids = [d for d in (queue_delivery(db, h, event, data, natural_key) for h in hooks) if d]
        for delivery_id in ids:
            _schedule(delivery_id)
        return ids
    except Exception:
        log.exception("webhooks: emitting %s for %s failed", event, user_id)
        return []


def _schedule(delivery_id, delay_ms=None):
    """Hand the delivery to the worker. Without Redis (tests, plain dev) the periodic job picks it up."""
    from dramatiq.brokers.stub import StubBroker
    from jobs import enqueue, runtime
    if isinstance(runtime.broker, StubBroker):
        return
    from jobs.webhooks import deliver_webhook
    enqueue(deliver_webhook, delivery_id, delay_ms=delay_ms)


# --- delivering ---------------------------------------------------------------------------------------------------

class _Response:
    def __init__(self, status_code, text):
        self.status_code, self.text = status_code, text


def _post(url, body, headers, address):
    """POST to `url` over a connection to `address`, the IP that check_url() just approved (SF-011: no second DNS
    lookup, so a rebinding host can't swap in an internal address between the check and the connect).

    TLS still uses the URL's host name for SNI and certificate verification, and the Host header names it too.
    No redirects, no retries (the delivery schedule retries)."""
    import certifi
    import urllib3
    parts = urlsplit(url)
    port = parts.port or (443 if parts.scheme == "https" else 80)
    path = parts.path or "/"
    if parts.query:
        path += "?" + parts.query
    name = f"[{parts.hostname}]" if ":" in parts.hostname else parts.hostname
    host_header = name if parts.port is None else f"{name}:{parts.port}"
    timeout = urllib3.Timeout(connect=TIMEOUT_SECONDS, read=TIMEOUT_SECONDS)
    if parts.scheme == "https":
        pool = urllib3.HTTPSConnectionPool(address, port, server_hostname=parts.hostname,
                                           assert_hostname=parts.hostname, cert_reqs="CERT_REQUIRED",
                                           ca_certs=certifi.where(), timeout=timeout, retries=False, maxsize=1)
    else:                                          # plain http: local development only (webhooks_allow_http)
        pool = urllib3.HTTPConnectionPool(address, port, timeout=timeout, retries=False, maxsize=1)
    try:
        response = pool.urlopen("POST", path, body=body, headers={**headers, "Host": host_header},
                                redirect=False, assert_same_host=False, preload_content=False)
        try:
            excerpt = response.read(RESPONSE_EXCERPT * 4, decode_content=True)
        finally:
            response.release_conn()
        return _Response(response.status, excerpt.decode("utf-8", "replace"))
    finally:
        pool.close()


def _outcome(code, error):
    if error and error.startswith("unsafe_url"):
        return "blocked_ssrf"
    if code is not None:
        return "ok" if 200 <= code < 300 else ("http_4xx" if code < 500 else "http_5xx")
    return "timeout" if error and "timeout" in error.lower() else "other"      # refused, TLS, DNS: "other"


def deliver(db, delivery_id, now=None, post=None, resolve=None, config=None):
    """One attempt for a pending delivery. Returns the delivery's new status (or None if there's nothing to do)."""
    delivery = db[DELIVERIES].find_one({"_id": delivery_id})
    if not delivery or delivery["status"] != "pending":
        return None
    if config is None:
        from flask import current_app
        config = current_app.config
    now = now or utcnow()
    hook = db[COLLECTION].find_one({"_id": delivery["webhook_id"]})
    if not hook or not hook.get("active", True) or hook.get("disabled_reason"):
        db[DELIVERIES].update_one({"_id": delivery_id}, {"$set": {"status": "cancelled", "next_attempt_at": None}})
        metrics.count("webhook_deliveries_total", outcome="disabled")        # OB-06
        return "cancelled"

    attempt = {"at": now, "status_code": None, "error": None, "duration_ms": None, "response": None}
    started = time.monotonic()
    try:
        addresses = check_url(hook["url"], allow_http=bool(config.get("webhooks_allow_http")), resolve=resolve)
        timestamp = int(now.replace(tzinfo=dt.timezone.utc).timestamp())
        body = delivery["payload"].encode("utf-8")
        response = (post or _post)(hook["url"], body, {
            "Content-Type": "application/json", "User-Agent": USER_AGENT,
            "CoreSync-Event": delivery["event"], "CoreSync-Delivery": delivery_id,
            SIGNATURE_HEADER: sign(unseal(hook, config), timestamp, body)}, address=addresses[0])
        attempt["status_code"] = response.status_code
        attempt["response"] = (getattr(response, "text", "") or "")[:RESPONSE_EXCERPT] or None
    except UnsafeURL as exc:
        attempt["error"] = f"unsafe_url: {exc}"
    except Exception as exc:                       # timeouts, refused connections, TLS errors
        attempt["error"] = type(exc).__name__
    attempt["duration_ms"] = int((time.monotonic() - started) * 1000)

    code = attempt["status_code"]
    metrics.count("webhook_deliveries_total", outcome=_outcome(code, attempt["error"]))     # OB-06: no URL, no hook id
    attempts = len(delivery["attempts"]) + 1
    hook_update = {"last_delivery_at": now}
    if code is not None and 200 <= code < 300:
        status, next_at = "delivered", None
        hook_update.update(last_success_at=now, consecutive_failures=0)
    elif code == 410:
        status, next_at = "failed", None
        hook_update.update(disabled_reason="gone")
    elif attempts >= MAX_ATTEMPTS or (attempt["error"] or "").startswith("unsafe_url"):
        status, next_at = "failed", None
    else:
        status, next_at = "pending", now + RETRY_DELAYS[attempts - 1]
    db[DELIVERIES].update_one({"_id": delivery_id}, {"$push": {"attempts": attempt},
                                                      "$set": {"status": status, "next_attempt_at": next_at}})
    if status == "failed" and code != 410:
        failures = (hook.get("consecutive_failures") or 0) + 1
        hook_update["consecutive_failures"] = failures
        if failures >= DISABLE_AFTER:
            hook_update["disabled_reason"] = "failing"
    db[COLLECTION].update_one({"_id": hook["_id"]}, {"$set": hook_update})
    if status == "pending":
        _schedule(delivery_id, delay_ms=int((next_at - now).total_seconds() * 1000))
    return status


def due(db, now=None, limit=200):
    """Ids of pending deliveries whose next attempt is due (for the periodic sweep)."""
    now = now or utcnow()
    return [d["_id"] for d in db[DELIVERIES].find({"status": "pending", "next_attempt_at": {"$lte": now}}, {"_id": 1})
            .sort("next_attempt_at", 1).limit(limit)]


def redeliver(db, delivery_id, now=None):
    """Send a delivered or failed delivery again (same id and payload; the log keeps every attempt)."""
    now = now or utcnow()
    db[DELIVERIES].update_one({"_id": delivery_id}, {"$set": {"status": "pending", "next_attempt_at": now,
                                                              "expires_at": now + dt.timedelta(days=LOG_DAYS)}})
    _schedule(delivery_id)


def public_delivery(doc, with_payload=False):
    out = {k: v for k, v in doc.items() if k not in ("payload", "expires_at")}
    if with_payload:
        out["payload"] = json.loads(doc["payload"])
    return out
