"""`Idempotency-Key` for creates (I-15.05, plans/15 §15.1; draft-ietf-httpapi-idempotency-key-header).

A client on a flaky network sends `Idempotency-Key: <unique string>` with a create and the same key when it retries.
The first request runs and its response is stored for 24 h; a retry gets that response back (plus
`Idempotent-Replayed: true`) instead of creating a second goal or check-in.

* Opt-in per endpoint: `@idempotent` on the handler (creates only). On other endpoints the header is ignored, so
  responses that carry secrets (MFA recovery codes, tokens) are never stored. Chat messages are left out on purpose:
  a stored response would keep the text outside its at-rest encryption (I-13.19).
* Scope: the authenticated user + the key. Anonymous requests are ignored (the handler answers 401 anyway).
* Same key, different request (method, path without `/api/v1`, body): 422 `IDEMPOTENCY_KEY_REUSED`.
* Same key while the first request still runs: 409 `IDEMPOTENCY_IN_PROGRESS` (`Retry-After: 1`). A pending record
  older than `PENDING_TIMEOUT` (crashed worker) is taken over.
* Stored: 2xx and 4xx (except 429). 3xx (legacy-path redirects), 429 and 5xx aren't final, so the record is dropped
  and a retry runs again.
* Records live in `idempotency_keys` (TTL index on `expires_at`), keyed by a hash of user + key, and are erased with
  the account (`util/account_deletion`).
"""
import datetime as dt
import hashlib
import re

from flask import Response, current_app, g, request
from pymongo.errors import DuplicateKeyError

from db.connection import get_db
from util.api_version import PREFIX
from util.http import error
from util.time_util import utcnow

HEADER = "Idempotency-Key"
REPLAYED_HEADER = "Idempotent-Replayed"
COLLECTION = "idempotency_keys"
TTL = dt.timedelta(hours=24)
PENDING_TIMEOUT = dt.timedelta(seconds=60)
MAX_STORED_BODY = 256 * 1024
KEY_RE = re.compile(r"^[\x21-\x7e]{1,255}$")       # visible ASCII, no spaces
KEPT_HEADERS = ("Location",)
G_KEY = "idempotency_record"


def idempotent(fn):
    """Mark a create handler as honouring `Idempotency-Key`. Put it directly above the function."""
    fn._idempotent = True
    return fn


def is_idempotent(view):
    while view is not None:
        if getattr(view, "_idempotent", False):
            return True
        view = getattr(view, "__wrapped__", None)
    return False


def _user_id():
    from auth.tokens import AuthError, authenticate    # avoid an import cycle at module load
    try:
        return authenticate()["_id"]
    except AuthError:
        return None


def _fingerprint():
    path = request.path[len(PREFIX):] if request.path.startswith(PREFIX + "/") else request.path
    digest = hashlib.sha256(f"{request.method} {path}\n".encode())
    digest.update(request.get_data(cache=True))
    return digest.hexdigest()


def _replay(record):
    stored = record["response"]
    headers = {**stored.get("headers", {}), REPLAYED_HEADER: "true"}
    return Response(stored["body"], stored["status"], content_type=stored["content_type"], headers=headers)


def _start():
    if request.method != "POST" or HEADER not in request.headers:
        return None
    if not is_idempotent(current_app.view_functions.get(request.endpoint)):
        return None
    key = request.headers.get(HEADER, "")
    if not KEY_RE.match(key):
        body, status = error(400, f"{HEADER} must be 1-255 visible ASCII characters.", code="IDEMPOTENCY_KEY_INVALID")
        return Response(body, status, content_type="application/json; charset=utf-8")
    user_id = _user_id()
    if user_id is None:
        return None
    record_id = hashlib.sha256(f"{user_id}\0{key}".encode()).hexdigest()
    fingerprint = _fingerprint()
    now = utcnow()
    collection = get_db()[COLLECTION]
    try:
        collection.insert_one({"_id": record_id, "user_id": user_id, "fingerprint": fingerprint, "state": "pending",
                               "created_at": now, "expires_at": now + TTL})
    except DuplicateKeyError:
        existing = collection.find_one({"_id": record_id}) or {}
        if existing.get("fingerprint") != fingerprint:
            body, status = error(422, f"This {HEADER} was already used for a different request.",
                                 code="IDEMPOTENCY_KEY_REUSED")
            return Response(body, status, content_type="application/json; charset=utf-8")
        if existing.get("state") == "done":
            return _replay(existing)
        # Pending: still running, unless its worker died (then take it over).
        taken = collection.update_one({"_id": record_id, "state": "pending",
                                       "created_at": {"$lt": now - PENDING_TIMEOUT}},
                                      {"$set": {"created_at": now, "expires_at": now + TTL}})
        if not taken.modified_count:
            body, status = error(409, "The original request with this key is still being processed.",
                                 code="IDEMPOTENCY_IN_PROGRESS")
            return Response(body, status, content_type="application/json; charset=utf-8", headers={"Retry-After": "1"})
    setattr(g, G_KEY, record_id)
    return None


def _finish(response):
    record_id = g.pop(G_KEY, None)
    if record_id is None:
        return response
    collection = get_db()[COLLECTION]
    status = response.status_code
    final = (200 <= status < 300 or 400 <= status < 500) and status != 429
    body = None if response.is_streamed or response.direct_passthrough else response.get_data()
    if not final or body is None or len(body) > MAX_STORED_BODY:
        collection.delete_one({"_id": record_id, "state": "pending"})
        return response
    headers = {name: response.headers[name] for name in KEPT_HEADERS if name in response.headers}
    collection.update_one({"_id": record_id}, {"$set": {
        "state": "done",
        # Text, not bytes: the record is part of the user's data export (JSON). API bodies are UTF-8 JSON.
        "response": {"status": status, "body": body.decode("utf-8", "replace"), "content_type": response.content_type,
                     "headers": headers},
    }})
    return response


def _abandon(exc):
    """A request that never produced a response leaves no pending record behind."""
    record_id = g.pop(G_KEY, None)
    if record_id is not None:
        get_db()[COLLECTION].delete_one({"_id": record_id, "state": "pending"})


def init_idempotency(app):
    """Register after `add_versioned_routes`, so a legacy-path redirect answers before a record is made."""
    app.before_request(_start)
    app.after_request(_finish)
    app.teardown_request(_abandon)
