"""Private calendar subscription URL (I-15.08, plans/15 §15.3).

* `GET /api/v1/calendar/<token>.ics`: no login, the secret token is the credential. Read-only; works with Apple,
  Google and Outlook "subscribe from URL". Unknown or revoked token → 404. ETag / If-None-Match → 304.
* `GET|POST|DELETE /users/<id>/calendar-feed`: show the URL, create/regenerate it (the old URL stops working), revoke.

Storage `calendar_feeds`, one per user: `_id` = sha256(token) for the lookup, the token itself Fernet-encrypted
(`secret`, same keys as MFA secrets) so Settings can show the URL again. Erased with the account; the export leaves
out `_id` and `secret`.
"""
import hashlib
import json
import secrets

from cryptography.fernet import InvalidToken
from flask import Blueprint, Response, current_app, request

from api_docs import api_doc
from auth.mfa import decrypt_secret, encrypt_secret
from db.connection import get_db
from decorator.returns_json import returns_json
from decorator.token_required import token_required
from calendar_feed.ics import build_calendar, etag_for
from util import reminder_schedule
from util.archive import ACTIVE
from util.json_util import custom_json_util
from util.rate_limit import _active_limiter
from util.time_util import utcnow

bp = Blueprint("calendar_feed", __name__)
COLLECTION = "calendar_feeds"
FETCH_LIMIT = (120, 3600)            # per feed: calendar apps poll every 15 min to a few hours
TOUCH_EVERY_SECONDS = 600            # `last_fetched_at` is written at most this often
TOKEN_BYTES = 32


def _hash(token):
    return hashlib.sha256(token.encode()).hexdigest()


def feed_url(token):
    base = (current_app.config.get("api_base_url") or current_app.config.get("app_base_url")
            or "http://localhost:5000").rstrip("/")
    return f"{base}/api/v1/calendar/{token}.ics"


def _state(doc):
    if not doc:
        return {"enabled": False, "url": None, "created_at": None, "last_fetched_at": None}
    try:
        token, _ = decrypt_secret(doc["secret"])
    except InvalidToken:      # encryption key rotated away: the user can regenerate
        token = None
    return {"enabled": token is not None, "url": feed_url(token) if token else None,
            "created_at": doc.get("created_at"), "last_fetched_at": doc.get("last_fetched_at")}


def _not_found():
    return Response("Not found\n", 404, content_type="text/plain; charset=utf-8",
                    headers={"Cache-Control": "no-store", "X-Robots-Tag": "noindex"})


@bp.route("/calendar/<token>.ics", methods=["GET", "HEAD"])
@api_doc(summary="Private ICS calendar feed (text/calendar); the token in the URL is the credential",
         description="Subscribe from Apple, Google or Outlook calendars. Unknown or revoked token: 404. "
                     "Supports ETag / If-None-Match (304). See docs/api/calendar-feed.md.",
         security=[], errors={404: {"NOT_FOUND"}, 429: {"RATE_LIMITED"}})
def feed(token):
    if not 20 <= len(token) <= 100:
        return _not_found()
    db = get_db()
    doc = db[COLLECTION].find_one({"_id": _hash(token)})
    if doc is None:
        return _not_found()
    limiter = _active_limiter()
    if limiter is not None:
        retry_after = limiter.hit(("calendar_feed", doc["_id"]), *FETCH_LIMIT)
        if retry_after:
            return Response("Too many requests\n", 429, content_type="text/plain; charset=utf-8",
                            headers={"Retry-After": str(int(retry_after))})
    user = db.users.find_one({"_id": doc["user_id"]})
    if user is None:
        return _not_found()
    user_id = user["_id"]
    actions = list(db.actions.find({"user_id": user_id, **ACTIVE}))
    goals = {x["_id"]: x.get("title") for x in db.goals.find({"user_id": user_id}, {"title": 1})}
    values = {x["_id"]: x.get("title") for x in db.values.find({"user_id": user_id}, {"title": 1})}
    body = build_calendar(actions, goals, values, reminder_schedule.user_timezone(user),
                          app_url=current_app.config.get("app_base_url") or None)

    now = utcnow()
    last = doc.get("last_fetched_at")
    if last is None or (now - last).total_seconds() > TOUCH_EVERY_SECONDS:
        db[COLLECTION].update_one({"_id": doc["_id"]}, {"$set": {"last_fetched_at": now}})

    tag = etag_for(body)
    headers = {"ETag": tag, "Cache-Control": "private, max-age=900", "X-Robots-Tag": "noindex",
               "Referrer-Policy": "no-referrer", "Content-Disposition": 'inline; filename="coresync.ics"'}
    if tag in request.headers.get("If-None-Match", ""):
        return Response(status=304, headers=headers)
    return Response(body, 200, content_type="text/calendar; charset=utf-8", headers=headers)


@bp.route("/users/<user_id>/calendar-feed", methods=["GET"])
@returns_json
@token_required
@api_doc(summary="The calendar feed URL and when a calendar last read it")
def get_feed(user_id):
    return json.dumps(_state(get_db()[COLLECTION].find_one({"user_id": user_id})), default=custom_json_util)


@bp.route("/users/<user_id>/calendar-feed", methods=["POST"])
@returns_json
@token_required
@api_doc(summary="Create or regenerate the calendar feed URL", success=201)
def create_feed(user_id):
    """Create the URL, or replace it: the previous URL stops working at once."""
    token = secrets.token_urlsafe(TOKEN_BYTES)
    collection = get_db()[COLLECTION]
    collection.delete_many({"user_id": user_id})
    collection.insert_one({"_id": _hash(token), "user_id": user_id, "secret": encrypt_secret(token),
                           "created_at": utcnow(), "last_fetched_at": None})
    return json.dumps(_state(collection.find_one({"user_id": user_id})), default=custom_json_util), 201


@bp.route("/users/<user_id>/calendar-feed", methods=["DELETE"])
@returns_json
@token_required
@api_doc(summary="Revoke the calendar feed URL (it answers 404 afterwards)", success=204)
def revoke_feed(user_id):
    get_db()[COLLECTION].delete_many({"user_id": user_id})
    return "", 204
