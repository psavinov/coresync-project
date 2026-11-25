"""In-house bot protection for public forms (plans/11 I-13.08). Replaces reCAPTCHA v2.

Three layers, none of them calls a third party:

1. **Honeypot**: a visually hidden `website` field that people never fill in.
2. **ALTCHA proof of work** (open-source protocol v1, widget `altcha@2`): the
   browser solves a small SHA-256 puzzle issued by `GET /auth/challenge`.
   Challenges are HMAC-signed with a key derived from SECRET_KEY, expire after
   10 minutes and can be used once (signatures are remembered in `altcha_used`).
3. **Minimum fill time**: a solution submitted less than MIN_FILL_SECONDS after
   its challenge was issued is rejected (bots submit instantly).

Rate limits on the endpoints are the fourth layer.
"""
import base64
import datetime
import hashlib
import hmac
import json
import logging
import time

import altcha
from flask import current_app
from pymongo.errors import DuplicateKeyError

from db.connection import get_db

log = logging.getLogger(__name__)

HONEYPOT_FIELD = "website"
PAYLOAD_FIELD = "altcha"
CHALLENGE_TTL_SECONDS = 600
MIN_FILL_SECONDS = 3
DEFAULT_MAX_NUMBER = 100_000     # ~0.1–0.5 s of work in a browser
USED = "altcha_used"
FAILURE_MESSAGE = "We couldn't verify you're human. Please try again."


def _hmac_key():
    return hmac.new(current_app.config["secret_key"].encode(), b"altcha-v1", hashlib.sha256).hexdigest()


def _now():
    return time.time()


def new_challenge():
    issued = int(_now())
    challenge = altcha.create_challenge_v1(
        hmac_key=_hmac_key(),
        max_number=int(current_app.config.get("altcha_max_number", DEFAULT_MAX_NUMBER)),
        expires=datetime.datetime.fromtimestamp(issued + CHALLENGE_TTL_SECONDS, datetime.timezone.utc),
        params={"issued": str(issued)},
    )
    data = challenge.to_dict()
    data.setdefault("maxnumber", data.get("max_number", challenge.max_number))
    return data


def _decode(payload):
    try:
        data = json.loads(base64.b64decode(payload, validate=True))
    except (ValueError, TypeError):
        return None
    return data if isinstance(data, dict) else None


def verify_human(body):
    """None if the submission looks human, else a short reason (for logs, never shown)."""
    if body.get(HONEYPOT_FIELD):
        return "honeypot"
    payload = body.get(PAYLOAD_FIELD)
    if not isinstance(payload, str) or not payload or len(payload) > 2000:
        return "missing"
    data = _decode(payload)
    if data is None:
        return "malformed"
    try:
        ok, _ = altcha.verify_solution_v1(payload, _hmac_key(), check_expires=True)
    except Exception:
        ok = False
    if not ok:
        return "invalid"
    issued = altcha.extract_params_v1(data).get("issued", ["0"])[0]
    try:
        if _now() - int(issued) < MIN_FILL_SECONDS:
            return "too_fast"
    except ValueError:
        return "invalid"
    try:
        get_db()[USED].insert_one({
            "_id": data["signature"],
            "expires_at": datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
            + datetime.timedelta(seconds=CHALLENGE_TTL_SECONDS),
        })
    except DuplicateKeyError:
        return "replayed"
    return None


def check_human(body):
    """Log and return the reason when the check fails."""
    reason = verify_human(body)
    if reason:
        log.info("Bot protection rejected a submission: %s", reason)
    return reason
