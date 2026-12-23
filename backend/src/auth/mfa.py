"""TOTP two-factor authentication with recovery codes (I-13.04, plans/13 §13.2 MFA).

Enrolment (all under `@requires_recent_auth`, so a stolen long-lived session can't add or remove a factor):

    GET    /users/{id}/mfa                     → {enabled, enrolled_at, recovery_codes_left}
    POST   /users/{id}/mfa/setup               → {secret, otpauth_uri}  (pending until confirmed)
    POST   /users/{id}/mfa/enable {code}       → {recovery_codes: [10 codes, shown once]}
    POST   /users/{id}/mfa/recovery-codes      → {recovery_codes}       (replaces the old set)
    DELETE /users/{id}/mfa                     → MFA off

Login: when the password (or Google) check passes and MFA is on, the login endpoints answer
`{"mfa_required": true, "mfa_token": …}` instead of a session. `mfa_token` is a 5-minute JWT (`aud` coresync-mfa,
`token_use` mfa), useless as an access token. `POST /auth/mfa {mfa_token, code | recovery_code}` then starts the
session. Wrong codes are throttled per account (MFA_THROTTLE); a TOTP step can't be reused (`mfa.last_step`), and a
recovery code works once.

Storage on the user: `mfa = {enabled, secret (Fernet-encrypted), enrolled_at, last_step, recovery: [{hash}]}`
and `mfa_pending = {secret, created_at}` during setup. The Fernet key comes from MFA_ENCRYPTION_KEY (falls back to
SECRET_KEY); the `*_PREVIOUS` keys still decrypt while rotating, and a secret is re-encrypted with the current key
whenever it's used. Recovery codes are 60-bit random, stored as bcrypt hashes (ASVS V6.5.2); sets created before that
are `{salt, hash}` with SHA-256 and keep working until they're used or replaced.

Enabling, disabling, new recovery codes and using a recovery code each send an in-app security alert and an email to
the account address (SF-007).
"""
import base64
import datetime
import hashlib
import hmac
import json
import logging
import secrets
import uuid

import bcrypt
import jwt
from cryptography.fernet import Fernet, InvalidToken, MultiFernet
from flask import Blueprint, current_app, g

from auth import totp
from auth.tokens import ALGORITHM, ISSUER, signing_keys
from db.connection import get_db
from decorator.recent_auth import requires_recent_auth
from decorator.returns_json import returns_json
from decorator.token_required import token_required
from util.http import error, json_body
from util.logging_setup import security_event
from util.rate_limit import FailureThrottle, rate_limit
from util.time_util import utcnow

log = logging.getLogger(__name__)

bp = Blueprint("mfa", __name__)

MFA_AUDIENCE = "coresync-mfa"
MFA_TOKEN_USE = "mfa"
MFA_TOKEN_MINUTES = 5
SETUP_MINUTES = 15
RECOVERY_CODES = 10
RECOVERY_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"   # no 0/O, 1/I
RECOVERY_GROUPS = 3                                       # XXXX-XXXX-XXXX: 12 × 5 bits = 60 bits
RECOVERY_ROUNDS = 10                                      # bcrypt cost: a login may have to check 10 hashes
MFA_THROTTLE = FailureThrottle("mfa", limit=5, per_seconds=15 * 60)


# --- secret encryption --------------------------------------------------------------------------------------------

def _fernet_key(material):
    return base64.urlsafe_b64encode(hashlib.sha256(f"coresync-mfa-v1:{material}".encode()).digest())


def _fernets():
    """Fernet instances, current key first, then keys that may still have encrypted older secrets."""
    cfg = current_app.config
    materials = [cfg.get("mfa_encryption_key") or cfg["secret_key"]]
    for extra in (cfg.get("mfa_encryption_key_previous"), cfg.get("secret_key_previous"), cfg["secret_key"]):
        if extra and extra not in materials:
            materials.append(extra)
    return [Fernet(_fernet_key(m)) for m in materials]


def encrypt_secret(secret):
    return _fernets()[0].encrypt(secret.encode()).decode()


def decrypt_secret(token):
    """(secret, token re-encrypted under the current key, or None when it already is). InvalidToken if no key fits."""
    fernets = _fernets()
    try:
        return fernets[0].decrypt(token.encode()).decode(), None
    except InvalidToken:
        secret = MultiFernet(fernets[1:]).decrypt(token.encode()).decode() if len(fernets) > 1 else None
        if secret is None:
            raise
        return secret, encrypt_secret(secret)


# --- recovery codes -----------------------------------------------------------------------------------------------

def _normalise_code(code):
    return "".join(ch for ch in str(code or "").upper() if ch.isalnum())


def _hash_code(code):
    return bcrypt.hashpw(_normalise_code(code).encode(), bcrypt.gensalt(RECOVERY_ROUNDS)).decode("ascii")


def _code_matches(record, code):
    code = _normalise_code(code)
    if "salt" in record:                                  # created before bcrypt
        return hmac.compare_digest(record["hash"], hashlib.sha256(f"{record['salt']}:{code}".encode()).hexdigest())
    return bcrypt.checkpw(code.encode(), record["hash"].encode("ascii"))


def new_recovery_codes(n=RECOVERY_CODES):
    """(codes to show once, records to store)."""
    codes, records = [], []
    for _ in range(n):
        raw = "".join(secrets.choice(RECOVERY_ALPHABET) for _ in range(4 * RECOVERY_GROUPS))
        code = "-".join(raw[i:i + 4] for i in range(0, len(raw), 4))
        codes.append(code)
        records.append({"hash": _hash_code(code)})
    return codes, records


def _matching_record(records, code):
    if len(_normalise_code(code)) != 4 * RECOVERY_GROUPS:
        return None
    for record in records or []:
        if _code_matches(record, code):
            return record
    return None


# --- state helpers --------------------------------------------------------------------------------------------------

def is_enabled(user):
    return bool((user or {}).get("mfa", {}).get("enabled"))


def status(user):
    mfa = (user or {}).get("mfa") or {}
    enrolled = mfa.get("enrolled_at")
    return {"enabled": bool(mfa.get("enabled")),
            "enrolled_at": enrolled.isoformat() + "Z" if enrolled else None,
            "recovery_codes_left": len(mfa.get("recovery") or []) if mfa.get("enabled") else 0}


def _notify(kind, user_id):
    """In-app security alert plus an email to the account address (SF-007)."""
    from notifications import producers
    from auth.security_alerts import factor_changed
    getattr(producers, kind)(user_id)
    factor_changed(user_id, kind)


def verify_totp(user, code, now=None):
    """True when `code` is the user's current TOTP; records the step so it can't be replayed."""
    mfa = user.get("mfa") or {}
    try:
        secret, rotated = decrypt_secret(mfa["secret"])
    except (InvalidToken, KeyError):
        log.error("MFA secret for user %s can't be decrypted (key rotated without *_PREVIOUS?)", user["_id"])
        return False
    step = totp.verify(secret, code, now=now, last_step=mfa.get("last_step"))
    if step is None:
        return False
    update = {"mfa.last_step": step}
    if rotated:
        update["mfa.secret"] = rotated
    # Atomic: two requests with the same code can't both pass.
    result = get_db().users.update_one(
        {"_id": user["_id"], "$or": [{"mfa.last_step": {"$exists": False}}, {"mfa.last_step": None},
                                     {"mfa.last_step": {"$lt": step}}]},
        {"$set": update})
    return bool(result.modified_count)


def use_recovery_code(user, code):
    record = _matching_record((user.get("mfa") or {}).get("recovery"), code)
    if record is None:
        return False
    result = get_db().users.update_one({"_id": user["_id"], "mfa.recovery.hash": record["hash"]},
                                       {"$pull": {"mfa.recovery": {"hash": record["hash"]}}})
    if result.modified_count:
        _notify("recovery_code_used", user["_id"])
        return True
    return False


# --- login challenge ------------------------------------------------------------------------------------------------

def challenge(user, method, remember=True):
    """The login response when a second factor is needed. The first step's "remember me" choice rides in the signed
    token (`rem`), so the second step can't change it (I-05.22)."""
    now = datetime.datetime.now(datetime.timezone.utc)
    payload = {"iss": ISSUER, "aud": MFA_AUDIENCE, "token_use": MFA_TOKEN_USE, "sub": user["_id"],
               "ver": user.get("token_version", 0), "method": method, "rem": bool(remember), "jti": uuid.uuid4().hex,
               "iat": now, "exp": now + datetime.timedelta(minutes=MFA_TOKEN_MINUTES)}
    kid, secret = signing_keys()[0]
    token = jwt.encode(payload, secret, ALGORITHM, headers={"kid": kid})
    security_event("login_mfa_required", user["_id"], method=method)
    return json.dumps({"mfa_required": True, "mfa_token": token, "methods": ["totp", "recovery_code"]})


def _decode_challenge(token):
    if not isinstance(token, str) or not token:
        return None
    try:
        kid = jwt.get_unverified_header(token).get("kid")
    except jwt.InvalidTokenError:
        return None
    for key_kid, secret in signing_keys():
        if key_kid != kid:
            continue
        try:
            claims = jwt.decode(token, secret, algorithms=[ALGORITHM], issuer=ISSUER, audience=MFA_AUDIENCE,
                                options={"require": ["exp", "sub", "iss", "aud"]})
        except jwt.InvalidTokenError:
            return None
        return claims if claims.get("token_use") == MFA_TOKEN_USE else None
    return None


INVALID = "That code didn't work. Check your authenticator app or use a recovery code."


@bp.route("/auth/mfa", methods=["POST"])
@rate_limit(10, 60, "mfa_login")
@returns_json
def complete_login():
    body = json_body()
    claims = _decode_challenge(body.get("mfa_token"))
    if claims is None:
        return error(401, "The login step expired. Please log in again.", code="MFA_EXPIRED")
    user = get_db().users.find_one({"_id": claims["sub"]})
    if user is None or claims.get("ver", 0) != user.get("token_version", 0) or not is_enabled(user):
        return error(401, "The login step expired. Please log in again.", code="MFA_EXPIRED")

    retry_after = MFA_THROTTLE.check(user["_id"])
    if retry_after:
        security_event("mfa_throttled", user["_id"], level=logging.WARNING)
        body_, status_ = error(429, "Too many requests, please try again later.", code="RATE_LIMITED")
        return body_, status_, {"Retry-After": str(retry_after)}

    code, recovery = body.get("code"), body.get("recovery_code")
    ok = (verify_totp(user, code) if code else use_recovery_code(user, recovery) if recovery else False)
    if not ok:
        MFA_THROTTLE.failed(user["_id"])
        security_event("login_failed", user["_id"], level=logging.WARNING, method=claims.get("method"),
                       reason="mfa_recovery" if recovery else "mfa_code")
        return error(401, INVALID, code="MFA_INVALID")

    MFA_THROTTLE.succeeded(user["_id"])
    method = claims.get("method") or "password"
    security_event("login_succeeded", user["_id"], method=method, mfa="recovery_code" if recovery else "totp")
    from analytics import track
    from auth.auth_controller import session_response
    track("user_logged_in", {"method": method}, user_id=user["_id"], locale=user.get("language"))
    return session_response(get_db().users.find_one({"_id": user["_id"]}), mfa=True,
                            remember=claims.get("rem", True) is not False)


# --- enrolment ------------------------------------------------------------------------------------------------------

@bp.route("/users/<user_id>/mfa", methods=["GET"])
@returns_json
@token_required
def get_status(user_id):
    return json.dumps(status(g.current_user))


@bp.route("/users/<user_id>/mfa/setup", methods=["POST"])
@rate_limit(10, 600, "mfa_setup")
@returns_json
@requires_recent_auth()
def setup(user_id):
    user = g.current_user
    if is_enabled(user):
        return error(409, "Two-step verification is already on.", code="MFA_ALREADY_ENABLED")
    secret = totp.generate_secret()
    get_db().users.update_one({"_id": user_id}, {"$set": {"mfa_pending": {
        "secret": encrypt_secret(secret), "created_at": utcnow()}}})
    return json.dumps({"secret": secret, "otpauth_uri": totp.otpauth_uri(secret, user.get("email") or user_id)})


@bp.route("/users/<user_id>/mfa/enable", methods=["POST"])
@rate_limit(10, 600, "mfa_enable")
@returns_json
@requires_recent_auth()
def enable(user_id):
    user = g.current_user
    if is_enabled(user):
        return error(409, "Two-step verification is already on.", code="MFA_ALREADY_ENABLED")
    pending = user.get("mfa_pending") or {}
    if not pending or utcnow() - pending["created_at"] > datetime.timedelta(minutes=SETUP_MINUTES):
        return error(409, "Start the setup again.", code="MFA_SETUP_EXPIRED")
    try:
        secret, _ = decrypt_secret(pending["secret"])
    except InvalidToken:
        return error(409, "Start the setup again.", code="MFA_SETUP_EXPIRED")
    step = totp.verify(secret, json_body().get("code"))
    if step is None:
        return error(400, INVALID, code="MFA_INVALID")
    codes, records = new_recovery_codes()
    result = get_db().users.update_one(
        {"_id": user_id, "mfa.enabled": {"$ne": True}},
        {"$set": {"mfa": {"enabled": True, "secret": encrypt_secret(secret), "enrolled_at": utcnow(),
                          "last_step": step, "recovery": records}},
         "$unset": {"mfa_pending": ""}})
    if not result.modified_count:
        return error(409, "Two-step verification is already on.", code="MFA_ALREADY_ENABLED")
    security_event("mfa_enabled", user_id)
    _notify("mfa_enabled", user_id)
    return json.dumps({"recovery_codes": codes})


@bp.route("/users/<user_id>/mfa/recovery-codes", methods=["POST"])
@rate_limit(5, 600, "mfa_recovery_codes")
@returns_json
@requires_recent_auth()
def regenerate_codes(user_id):
    if not is_enabled(g.current_user):
        return error(409, "Two-step verification is off.", code="MFA_NOT_ENABLED")
    codes, records = new_recovery_codes()
    get_db().users.update_one({"_id": user_id}, {"$set": {"mfa.recovery": records}})
    security_event("mfa_recovery_codes_regenerated", user_id)
    _notify("mfa_recovery_codes_changed", user_id)
    return json.dumps({"recovery_codes": codes})


@bp.route("/users/<user_id>/mfa", methods=["DELETE"])
@rate_limit(5, 600, "mfa_disable")
@returns_json
@requires_recent_auth()
def disable(user_id):
    if not is_enabled(g.current_user):
        return error(409, "Two-step verification is off.", code="MFA_NOT_ENABLED")
    get_db().users.update_one({"_id": user_id}, {"$unset": {"mfa": "", "mfa_pending": ""}})
    security_event("mfa_disabled", user_id, level=logging.WARNING)
    _notify("mfa_disabled", user_id)
    return json.dumps(status({}))
