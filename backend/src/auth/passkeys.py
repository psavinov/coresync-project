"""Passkeys / WebAuthn (I-13.20, plans/13 §13.2 MFA "later: passkeys"): passwordless, phishing-resistant sign-in.

Enrolment (signed in; adding or removing one needs a recent login, like MFA changes):

    GET    /users/{id}/passkeys                      → {items: [{id, name, created_at, last_used_at, synced}]}
    POST   /users/{id}/passkeys/options              → {state, options}   (PublicKeyCredentialCreationOptions JSON)
    POST   /users/{id}/passkeys {state, credential, name?}  → 201 the new passkey
    PATCH  /users/{id}/passkeys/{pid} {name}         → renamed
    DELETE /users/{id}/passkeys/{pid}                → 204

Sign-in (discoverable credentials, so no email is typed and none is revealed):

    POST /auth/passkey/options                       → {state, options}   (PublicKeyCredentialRequestOptions JSON)
    POST /auth/passkey {state, credential}           → the usual session response

Ceremonies use the `webauthn` library (py_webauthn). Each challenge is random, stored in `webauthn_challenges`
(TTL CHALLENGE_MINUTES) and deleted when used, so it works once. User verification (PIN / biometrics) is required,
so a passkey sign-in counts as multi-factor: the session is MFA-backed (`mfa_at`, I-13.05) and skips the TOTP step.

Relying party: WEBAUTHN_RP_ID (default: the host of APP_BASE_URL) and WEBAUTHN_ORIGINS (comma-separated, default
APP_BASE_URL); `localhost` works over plain http, as browsers treat it as a secure context.

Stored per passkey (`passkeys`): credential id, COSE public key, sign count, transports, AAGUID, backup state and a
name. The WebAuthn user handle is a random 32 bytes per account (`users.passkey_handle`), never the user id or email.
Adding or removing a passkey sends a security notification. Passkeys are the user's data: exported and erased with
the account.
"""
import datetime
import json
import logging
import secrets
from urllib.parse import urlparse

from flask import Blueprint, current_app, g

from db.connection import get_db
from db.model.base import new_id
from decorator.recent_auth import requires_recent_auth
from decorator.returns_json import returns_json
from decorator.token_required import token_required
from util.http import error, json_body
from util.logging_setup import security_event
from util.rate_limit import rate_limit
from util.time_util import utcnow

log = logging.getLogger(__name__)

bp = Blueprint("passkeys", __name__)

COLLECTION = "passkeys"
CHALLENGES = "webauthn_challenges"
CHALLENGE_MINUTES = 5
MAX_PASSKEYS = 10
MAX_NAME = 60
RP_NAME = "CoreSync"
TIMEOUT_MS = CHALLENGE_MINUTES * 60 * 1000


# --- relying party ----------------------------------------------------------------------------------------------------

def origins(config=None):
    config = config or current_app.config
    raw = config.get("webauthn_origins") or config.get("app_base_url") or "http://localhost:3000"
    values = raw if isinstance(raw, (list, tuple)) else str(raw).split(",")
    return [o.strip().rstrip("/") for o in values if o.strip()]


def rp_id(config=None):
    config = config or current_app.config
    return config.get("webauthn_rp_id") or urlparse(origins(config)[0]).hostname or "localhost"


# --- challenges ---------------------------------------------------------------------------------------------------------

def _new_challenge(db, purpose, user_id=None):
    challenge = secrets.token_bytes(32)
    state = new_id()
    db[CHALLENGES].insert_one({"_id": state, "challenge": challenge, "purpose": purpose, "user_id": user_id,
                               "expires_at": utcnow() + datetime.timedelta(minutes=CHALLENGE_MINUTES)})
    return state, challenge


def _take_challenge(db, state, purpose, user_id=None):
    """The challenge bytes for `state`, deleted so it can't be used twice; None when unknown, expired or not ours."""
    if not isinstance(state, str) or not 0 < len(state) <= 64:
        return None
    record = db[CHALLENGES].find_one_and_delete({"_id": state, "purpose": purpose, "user_id": user_id})
    if record is None or record["expires_at"] < utcnow():
        return None
    return bytes(record["challenge"])


# --- helpers ----------------------------------------------------------------------------------------------------------

def _public(passkey):
    def iso(value):
        return value.isoformat() + "Z" if value else None
    return {"id": passkey["_id"], "name": passkey.get("name") or "", "created_at": iso(passkey.get("created_at")),
            "last_used_at": iso(passkey.get("last_used_at")), "synced": bool(passkey.get("backed_up"))}


def _notify(kind, user_id):
    """In-app security alert plus an email to the account address (SF-007)."""
    from notifications import producers
    from auth.security_alerts import factor_changed
    getattr(producers, kind)(user_id)
    factor_changed(user_id, kind)


def _user_handle(db, user):
    handle = user.get("passkey_handle")
    if handle:
        return bytes(handle)
    handle = secrets.token_bytes(32)
    db.users.update_one({"_id": user["_id"], "passkey_handle": {"$exists": False}}, {"$set": {"passkey_handle": handle}})
    return bytes(db.users.find_one({"_id": user["_id"]}, {"passkey_handle": 1})["passkey_handle"])


def _clean_name(name, fallback):
    if name is None:
        return fallback
    if not isinstance(name, str):
        return None
    name = " ".join(name.split())[:MAX_NAME]
    return name or fallback


def has_passkeys(user_id, db=None):
    return bool((db or get_db())[COLLECTION].count_documents({"user_id": user_id}, limit=1))


# --- enrolment --------------------------------------------------------------------------------------------------------

@bp.route("/users/<user_id>/passkeys", methods=["GET"])
@returns_json
@token_required
def list_passkeys(user_id):
    items = get_db()[COLLECTION].find({"user_id": user_id}).sort("created_at", 1)
    return json.dumps({"items": [_public(p) for p in items]})


@bp.route("/users/<user_id>/passkeys/options", methods=["POST"])
@rate_limit(10, 600, "passkey_options")
@returns_json
@requires_recent_auth()
def registration_options(user_id):
    from webauthn import generate_registration_options, options_to_json
    from webauthn.helpers.structs import (AuthenticatorSelectionCriteria, PublicKeyCredentialDescriptor,
                                          ResidentKeyRequirement, UserVerificationRequirement)
    db, user = get_db(), g.current_user
    existing = list(db[COLLECTION].find({"user_id": user_id}, {"credential_id": 1}))
    if len(existing) >= MAX_PASSKEYS:
        return error(409, f"You can have up to {MAX_PASSKEYS} passkeys.", code="PASSKEY_LIMIT")
    state, challenge = _new_challenge(db, "register", user_id)
    options = generate_registration_options(
        rp_id=rp_id(), rp_name=RP_NAME, user_id=_user_handle(db, user),
        user_name=user.get("email") or user_id, user_display_name=user.get("name") or user.get("email") or "",
        challenge=challenge, timeout=TIMEOUT_MS,
        authenticator_selection=AuthenticatorSelectionCriteria(
            resident_key=ResidentKeyRequirement.REQUIRED, user_verification=UserVerificationRequirement.REQUIRED),
        exclude_credentials=[PublicKeyCredentialDescriptor(id=bytes(p["credential_id"])) for p in existing])
    return json.dumps({"state": state, "options": json.loads(options_to_json(options))})


@bp.route("/users/<user_id>/passkeys", methods=["POST"])
@rate_limit(10, 600, "passkey_register")
@returns_json
@requires_recent_auth()
def register(user_id):
    from webauthn import verify_registration_response
    from webauthn.helpers.exceptions import WebAuthnException
    db, body = get_db(), json_body()
    name = _clean_name(body.get("name"), "Passkey")
    if name is None:
        return error(400, "`name` must be text.", code="VALIDATION_ERROR", fields=[{"field": "name", "rule": "type"}])
    challenge = _take_challenge(db, body.get("state"), "register", user_id)
    if challenge is None:
        return error(409, "The passkey setup expired. Please try again.", code="PASSKEY_EXPIRED")
    if db[COLLECTION].count_documents({"user_id": user_id}) >= MAX_PASSKEYS:
        return error(409, f"You can have up to {MAX_PASSKEYS} passkeys.", code="PASSKEY_LIMIT")
    credential = body.get("credential")
    try:
        verified = verify_registration_response(
            credential=credential, expected_challenge=challenge, expected_rp_id=rp_id(), expected_origin=origins(),
            require_user_verification=True)
    except (WebAuthnException, ValueError, TypeError, KeyError) as exc:
        security_event("passkey_register_failed", user_id, level=logging.WARNING, reason=type(exc).__name__)
        return error(400, "This passkey couldn't be verified. Please try again.", code="PASSKEY_INVALID")
    if db[COLLECTION].find_one({"credential_id": verified.credential_id}, {"_id": 1}):
        return error(409, "This passkey is already registered.", code="PASSKEY_EXISTS")
    now = utcnow()
    transports = (credential.get("response") or {}).get("transports") if isinstance(credential, dict) else None
    passkey = {
        "_id": new_id(), "user_id": user_id, "credential_id": verified.credential_id,
        "public_key": verified.credential_public_key, "sign_count": verified.sign_count,
        "transports": [t for t in (transports or []) if isinstance(t, str)][:8],
        "aaguid": verified.aaguid, "device_type": str(verified.credential_device_type.value),
        "backed_up": bool(verified.credential_backed_up), "name": name, "created_at": now, "last_used_at": None,
    }
    db[COLLECTION].insert_one(passkey)
    security_event("passkey_added", user_id)
    _notify("passkey_added", user_id)
    return json.dumps(_public(passkey)), 201


@bp.route("/users/<user_id>/passkeys/<passkey_id>", methods=["PATCH"])
@rate_limit(30, 600, "passkey_rename")
@returns_json
@token_required
def rename(user_id, passkey_id):
    name = _clean_name(json_body().get("name"), None)
    if not name:
        return error(400, "Give the passkey a name.", code="VALIDATION_ERROR", fields=[{"field": "name", "rule": "required"}])
    db = get_db()
    passkey = db[COLLECTION].find_one_and_update({"_id": passkey_id[:64], "user_id": user_id},
                                                 {"$set": {"name": name}}, return_document=True)
    if passkey is None:
        return error(404, "Passkey not found.", code="NOT_FOUND")
    return json.dumps(_public(passkey))


@bp.route("/users/<user_id>/passkeys/<passkey_id>", methods=["DELETE"])
@rate_limit(10, 600, "passkey_delete")
@returns_json
@requires_recent_auth()
def remove(user_id, passkey_id):
    result = get_db()[COLLECTION].delete_one({"_id": passkey_id[:64], "user_id": user_id})
    if not result.deleted_count:
        return error(404, "Passkey not found.", code="NOT_FOUND")
    security_event("passkey_removed", user_id, level=logging.WARNING)
    _notify("passkey_removed", user_id)
    return "", 204


# --- sign-in ----------------------------------------------------------------------------------------------------------

@bp.route("/auth/passkey/options", methods=["POST"])
@rate_limit(20, 60, "passkey_login_options")
@returns_json
def authentication_options():
    from webauthn import generate_authentication_options, options_to_json
    from webauthn.helpers.structs import UserVerificationRequirement
    state, challenge = _new_challenge(get_db(), "login")
    options = generate_authentication_options(rp_id=rp_id(), challenge=challenge, timeout=TIMEOUT_MS,
                                              user_verification=UserVerificationRequirement.REQUIRED)
    return json.dumps({"state": state, "options": json.loads(options_to_json(options))})


INVALID_LOGIN = "That passkey didn't work. Try again or log in with your password."


@bp.route("/auth/passkey", methods=["POST"])
@rate_limit(10, 60, "passkey_login")
@returns_json
def login():
    from webauthn import verify_authentication_response
    from webauthn.helpers import base64url_to_bytes
    from webauthn.helpers.exceptions import WebAuthnException
    db, body = get_db(), json_body()
    challenge = _take_challenge(db, body.get("state"), "login")
    if challenge is None:
        return error(401, "The login step expired. Please try again.", code="PASSKEY_EXPIRED")
    credential = body.get("credential")
    try:
        credential_id = base64url_to_bytes(credential["rawId"] if isinstance(credential, dict) else "")
    except (KeyError, ValueError, TypeError):
        credential_id = b""
    passkey = db[COLLECTION].find_one({"credential_id": credential_id}) if credential_id else None
    user = db.users.find_one({"_id": passkey["user_id"]}) if passkey else None
    if passkey is None or user is None:
        security_event("login_failed", level=logging.WARNING, method="passkey", reason="unknown_credential")
        return error(401, INVALID_LOGIN, code="PASSKEY_INVALID")
    handle = (credential.get("response") or {}).get("userHandle")
    try:
        verified = verify_authentication_response(
            credential=credential, expected_challenge=challenge, expected_rp_id=rp_id(), expected_origin=origins(),
            credential_public_key=bytes(passkey["public_key"]), credential_current_sign_count=passkey.get("sign_count", 0),
            require_user_verification=True)
        if handle and base64url_to_bytes(handle) != bytes(user.get("passkey_handle") or b""):
            raise ValueError("user handle mismatch")
    except (WebAuthnException, ValueError, TypeError, KeyError) as exc:
        security_event("login_failed", user["_id"], level=logging.WARNING, method="passkey", reason=type(exc).__name__)
        return error(401, INVALID_LOGIN, code="PASSKEY_INVALID")

    db[COLLECTION].update_one({"_id": passkey["_id"]}, {"$set": {
        "sign_count": verified.new_sign_count, "last_used_at": utcnow(),
        "backed_up": bool(verified.credential_backed_up)}})
    security_event("login_succeeded", user["_id"], method="passkey")
    from analytics import track
    from auth.auth_controller import session_response
    track("user_logged_in", {"method": "passkey"}, user_id=user["_id"], locale=user.get("language"))
    from auth.sessions import remember_requested
    return session_response(user, mfa=True, remember=remember_requested(body.get("remember")))   # I-05.22
