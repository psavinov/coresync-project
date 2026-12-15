import json
import logging
from analytics import track
from util import reminder_schedule
from util.logging_setup import security_event
from util.profiles import ensure_profile
from util.age import MIN_APP_AGE, may_use_app
from datetime import datetime
from pydantic import TypeAdapter
from util.time_util import utcnow
from util.account_deletion import erase_user_data
from util import data_export
from flask import Blueprint, Response, g, request
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

from auth.sessions import create_session, revoke_all_sessions
from auth.tokens import issue_token
from db.connection import get_db
from metrics import count
from db.model.user import User, UserUpdate
from decorator.returns_json import returns_json
from decorator.recent_auth import recent_auth_error, requires_recent_auth
from decorator.token_required import token_required
from util.http import error, json_body, not_found
from util.passwords import hash_password, password_problem, problem_code, verify_password
from util.email_domains import is_disposable
from auth.email_change import request_email_change
from auth.verification import send_verification_email
from auth.security_alerts import remember_device
from auth.auth_controller import onboarding_json, user_json_with_flags
from auth import beta_invites
from auth.consents import record_consent, record_signup_consents
from util.rate_limit import hit as rate_limit_hit, rate_limit, too_many_requests
from util.bot_protection import FAILURE_MESSAGE, check_human
from util.users import find_user_by_email, normalize_email
from util.ui_hints import HINT_IDS, MAX_DISMISSED, ui_hints_json
from flask import current_app
from google.oauth2 import id_token  # noqa: F401  (tests patch id_token.verify_oauth2_token through this module)
from util.google_auth import verify_google_id_token

bp = Blueprint("user", __name__)

# Fields a client may provide at signup; everything else is server-controlled (BE-15).
SIGNUP_FIELDS = ("name", "email", "password", "date_of_birth",
                 "agreed_with_terms", "subscribed_to_news", "language", "theme")
# No longer collected (data minimisation, plans/05 §5.3/§5.7): gender and age range (I-05.21), the free-text
# location (I-05.19: `profiles.city_id` from the city picker). Old clients may still send them: ignored.
RETIRED_FIELDS = ("gender", "age_range", "location")
EMAIL_TAKEN = "User with this email already exists, please login instead."
# SF-008/SF-014: email-change requests per account (each one mails the new and the current address).
EMAIL_CHANGE_LIMIT, EMAIL_CHANGE_WINDOW = 3, 3600
DISPOSABLE_EMAIL = "Please use a permanent email address; throwaway addresses can't receive account emails."   # I-13.09
DOB = TypeAdapter(datetime)
INVITE_REQUIRED = "CoreSync is in a private beta: you need an invite code to sign up."   # BR-19
INVITE_INVALID = "This invite code isn't valid or has been used up."
AGE_RESTRICTED = ("Thanks for your interest! CoreSync is for people aged 16 and over, "
                  "so we can't create an account for you yet.")


def _claim_invite(body, user_bson):
    """BR-19: during the private beta only people with an invite code can create an account. Called last, after
    every other check, so a refused sign-up doesn't use a place; the code is kept on the user. Returns an error
    response, or None (open sign-up, or a place was taken)."""
    if not beta_invites.required(current_app.config):
        return None
    code = body.get("invite_code")
    if not (isinstance(code, str) and code.strip()):
        return error(403, INVITE_REQUIRED, code="INVITE_REQUIRED", fields={"invite_code": INVITE_REQUIRED})
    invite = beta_invites.claim(get_db(), current_app.config, code)
    if not invite:
        return error(400, INVITE_INVALID, code="INVITE_INVALID", fields={"invite_code": INVITE_INVALID})
    user_bson["invite_code"] = invite
    return None


def _insert_new_user(body, user_bson):
    """Takes the invite place (beta), then stores the account; gives the place back if the email turned out taken."""
    problem = _claim_invite(body, user_bson)
    if problem:
        return problem
    try:
        get_db().users.insert_one(user_bson)
    except DuplicateKeyError:
        beta_invites.release(get_db(), user_bson.get("invite_code"))
        return error(400, EMAIL_TAKEN, code="EMAIL_TAKEN")
    return None


@bp.route("/signup/options", methods=["GET"])
@returns_json
def signup_options():
    """Public: what the sign-up form must ask for. `invite_required` during the private beta (BR-19)."""
    return json.dumps({"invite_required": beta_invites.required(current_app.config)})


@bp.route("/users", methods=["POST"])
@rate_limit(5, 60, "signup")
@returns_json
def create_user():
    body = json_body()
    if check_human(body):
        return error(400, FAILURE_MESSAGE, code="CAPTCHA_FAILED")

    user_json = {k: body[k] for k in SIGNUP_FIELDS if k in body}

    # I-04.14: signing up with Google needs no password; email and name come from the verified ID token.
    google_user = None
    if body.get("google_credential") is not None:
        google_user, problem = verify_google_signup(body.get("google_credential"))
        if problem:
            return problem
        user_json["email"] = google_user["email"]
        user_json["name"] = (google_user.get("name") or user_json.get("name") or "").strip() or google_user["email"].split("@")[0]
        user_json.pop("password", None)


    user_json["email"] = normalize_email(user_json.get("email"))
    if google_user is None and is_disposable(user_json["email"]):
        return error(400, DISPOSABLE_EMAIL, code="DISPOSABLE_EMAIL", fields={"email": DISPOSABLE_EMAIL})
    if find_user_by_email(user_json["email"]):
        return error(400, EMAIL_TAKEN, code="EMAIL_TAKEN")

    if google_user is None:
        password = user_json.get("password")
        if not isinstance(password, str) or not password:
            return error(400, "Password is required.", code="PASSWORD_REQUIRED")
        problem = password_problem(password, (user_json.get("name"), user_json.get("email")))
        if problem:
            return error(400, problem, code=problem_code(problem))
    if user_json.get("agreed_with_terms") is not True:
        return error(400, "You must agree with terms and conditions.", code="TERMS_REQUIRED")
    # I-13.11: 16+ only. The date of birth is validated as a date by the User model below.
    dob = DOB.validate_python(user_json["date_of_birth"]) if user_json.get("date_of_birth") else None
    if dob is None:
        return error(400, "Please enter your date of birth.", code="DOB_REQUIRED")
    if not may_use_app(dob, utcnow().date()):
        return error(400, AGE_RESTRICTED, code="AGE_RESTRICTED", params={"min_age": MIN_APP_AGE})

    # The source is decided by how the user authenticates, never by the client (BE-15).
    if google_user is None:
        user_json["password"] = hash_password(password)
        user_json.update(source="CORESYNC", email_verified=False, token_version=0)
    else:
        user_json.update(source="google", email_verified=True, token_version=0)

    user = User(**user_json)
    user_bson = user.to_bson()
    user_bson["_id"] = user.id
    user_bson.update(_google_binding(google_user))
    problem = _insert_new_user(body, user_bson)
    if problem:
        return problem

    record_signup_consents(user.id, user_bson.get("subscribed_to_news"))   # I-13.10
    ensure_profile(get_db(), {**user_bson, "_id": user.id})               # I-05.03: private defaults
    user_bson = get_db().users.find_one({"_id": user.id})
    if google_user is None:
        send_verification_email(user_bson)   # Google already verified the address
    remember_device(user.id)                 # the sign-up device is known, not "new"
    track("user_signed_up", {"method": "google" if google_user else "password"}, user_id=user.id, locale=user_bson.get("language"))
    session = create_session(user_bson)
    user.token = issue_token(user_bson, session_id=session["_id"])
    return user_json_with_flags(user, user_bson)


@bp.route("/users/<user_id>", methods=["PATCH"])
@returns_json
@token_required
def update_user(user_id):
    payload = {k: v for k, v in json_body().items() if k not in RETIRED_FIELDS}   # I-05.21
    update = UserUpdate(**payload).to_update_bson()
    previous_news = (g.current_user or {}).get("subscribed_to_news")

    new_email = None
    if "email" in update:
        email = normalize_email(update.pop("email"))
        current = get_db().users.find_one({"_id": user_id}) or {}
        # B-018: a new address doesn't switch here; it's confirmed by a link, and the current address is told.
        if email != normalize_email(current.get("email")):
            # I-13.06: a stolen session can't move the account to another address. SF-008: re-auth comes before
            # any lookup, so a stale session learns nothing about which addresses have accounts.
            problem = recent_auth_error()
            if problem:
                return problem
            # SF-008/SF-014: every attempt counts (taken, disposable or sent), per account whatever the IP: caps
            # both the EMAIL_TAKEN oracle and confirmation mails to arbitrary addresses.
            retry_after = rate_limit_hit(("email_change", user_id), EMAIL_CHANGE_LIMIT, EMAIL_CHANGE_WINDOW)
            if retry_after:
                return too_many_requests(retry_after, "email_change")
            if is_disposable(email):
                return error(400, DISPOSABLE_EMAIL, code="DISPOSABLE_EMAIL", fields={"email": DISPOSABLE_EMAIL})
            existing = find_user_by_email(email)
            if existing and existing["_id"] != user_id:
                return error(400, EMAIL_TAKEN, code="EMAIL_TAKEN")
            new_email = email

    updated_user = get_db().users.find_one_and_update(
        {"_id": user_id}, {"$set": update},
        return_document=ReturnDocument.AFTER)
    if updated_user is None:
        return not_found("User")
    if new_email:
        request_email_change(updated_user, new_email)
        updated_user = get_db().users.find_one({"_id": user_id})
    if "timezone" in update and update["timezone"] != (g.current_user or {}).get("timezone"):
        reminder_schedule.resync_user(get_db(), user_id, reminder_schedule.user_timezone(updated_user))   # I-08.11
    if "subscribed_to_news" in update and update["subscribed_to_news"] != previous_news:
        record_consent(user_id, "marketing", update["subscribed_to_news"], source="settings")

    return user_json_with_flags(User(**updated_user), updated_user)


@bp.route("/users/<user_id>", methods=["DELETE"])
@rate_limit(5, 600, "delete_account")
@returns_json
@requires_recent_auth(password_field="password")   # I-13.06: Google-only accounts re-authenticate first
def delete_user(user_id):
    """I-05.09: re-authenticate (current password, or the account email for Google-only accounts), then erase."""
    body = request.get_json(silent=True) or {}
    user = g.current_user or {}
    if user.get("password"):
        password = body.get("password")
        if not verify_password(password, user["password"]):
            return error(400, "Your current password is incorrect.", code="WRONG_PASSWORD")
    elif not isinstance(body.get("confirm_email"), str) or not user.get("email") \
            or normalize_email(body["confirm_email"]) != normalize_email(user["email"]):
        return error(400, "Type your account email to confirm.", code="CONFIRMATION_MISMATCH")

    # E-10.16: a running subscription is cancelled at Stripe before anything is deleted; if Stripe can't be reached
    # the deletion stops here (the user retries) rather than leaving a charge behind.
    from billing.service import cancel_for_deletion
    from billing.stripe_api import StripeError
    try:
        cancel_for_deletion(get_db(), user_id)
    except StripeError:
        logging.getLogger(__name__).exception("billing: subscription not cancelled; account deletion stopped")
        return error(503, "We couldn't cancel your subscription just now, so your account wasn't deleted. Please try "
                          "again in a few minutes.", code="BILLING_UNAVAILABLE")

    # BE-08: remove the account first so a failure part-way never leaves a user
    # without data; then cascade to everything the user owns (idempotent).
    removed = get_db().users.find_one_and_delete({"_id": user_id})
    if removed is None:
        return not_found("User")
    try:
        erase_user_data(get_db(), user_id, current_app.config["secret_key"],
                        current_app.config.get("secret_key_previous"))
    except Exception:
        count("privacy_requests_total", kind="erasure", outcome="failed")   # OB-11
        raise
    revoke_all_sessions(user_id)
    security_event("account_deleted", user_id)      # SF-031: the hash outlives the account only in the log stream
    count("domain_events_total", event="account_deleted")               # OB-11
    count("privacy_requests_total", kind="erasure", outcome="completed")

    return User(**removed).to_json()


ONBOARDING_STATUSES = ("in_progress", "done", "skipped")
ONBOARDING_LAST_STEP = 5
ONBOARDING_MAX_IDS = 10


def _id_list(value):
    return isinstance(value, list) and len(value) <= ONBOARDING_MAX_IDS and all(
        isinstance(item, str) and 0 < len(item) <= 64 for item in value)


@bp.route("/users/<user_id>/onboarding", methods=["PUT"])
@bp.route("/api/v1/users/<user_id>/onboarding", methods=["PUT"])
@returns_json
@token_required
def save_onboarding(user_id):
    """I-04.17: where the first-login wizard is (`step`), so it resumes after a reload, and whether it was finished
    or skipped. `value_ids` / `goal_ids` are the items the wizard created, for the later steps."""
    body = json_body()
    status, step = body.get("status"), body.get("step", 0)
    if status not in ONBOARDING_STATUSES:
        return error(400, f"status must be one of: {', '.join(ONBOARDING_STATUSES)}.", code="BAD_REQUEST")
    if not isinstance(step, int) or isinstance(step, bool) or not 0 <= step <= ONBOARDING_LAST_STEP:
        return error(400, f"step must be a whole number from 0 to {ONBOARDING_LAST_STEP}.", code="BAD_REQUEST")
    ids = {key: body.get(key, []) for key in ("value_ids", "goal_ids")}
    if not all(_id_list(v) for v in ids.values()):
        return error(400, f"value_ids and goal_ids must be lists of at most {ONBOARDING_MAX_IDS} ids.", code="BAD_REQUEST")
    now = utcnow()
    state = {"status": status, "step": step, **ids, "updated_at": now}
    if status != "in_progress":
        state["finished_at"] = now
    get_db().users.update_one({"_id": user_id}, {"$set": {"onboarding": state}})
    return json.dumps({"onboarding": onboarding_json(state)})


@bp.route("/users/<user_id>/ui-hints", methods=["PUT"])
@bp.route("/api/v1/users/<user_id>/ui-hints", methods=["PUT"])
@rate_limit(30, 60, "ui_hints")
@returns_json
@token_required
def save_ui_hints(user_id):
    """DS-20: contextual tips. Exactly one of `dismiss` (a tip id: never show it again, on any device), `off`
    (true / false: all tips off or on) or `reset: true` (show every tip again, and turn tips back on)."""
    body = json_body()
    keys = [k for k in ("dismiss", "off", "reset") if k in body]
    if len(keys) != 1:
        return error(400, "Send exactly one of: dismiss, off, reset.", code="BAD_REQUEST")
    users = get_db().users
    if keys == ["dismiss"]:
        hint = body["dismiss"]
        if hint not in HINT_IDS:
            return error(400, f"dismiss must be one of: {', '.join(HINT_IDS)}.", code="BAD_REQUEST")
        users.update_one({"_id": user_id, "ui_hints.dismissed": {"$not": {"$size": MAX_DISMISSED}}},
                         {"$addToSet": {"ui_hints.dismissed": hint}})
    elif keys == ["off"]:
        if not isinstance(body["off"], bool):
            return error(400, "off must be true or false.", code="BAD_REQUEST")
        users.update_one({"_id": user_id}, {"$set": {"ui_hints.off": body["off"]}})
    else:
        if body["reset"] is not True:
            return error(400, "reset must be true.", code="BAD_REQUEST")
        users.update_one({"_id": user_id}, {"$set": {"ui_hints": {"off": False, "dismissed": []}}})
    doc = users.find_one({"_id": user_id}, {"ui_hints": 1}) or {}
    return json.dumps({"ui_hints": ui_hints_json(doc.get("ui_hints"))})


@bp.route("/users/<user_id>/export", methods=["GET"])
@bp.route("/api/v1/users/<user_id>/export", methods=["GET"])
@rate_limit(3, 3600, "data_export")
@returns_json
@token_required
def export_user_data(user_id):
    """I-05.10: everything we hold about the user as a ZIP of JSON files (GDPR Art. 15/20)."""
    try:
        filename, payload = data_export.build_zip(get_db(), user_id)
    except data_export.ExportTooLarge:
        count("privacy_requests_total", kind="export", outcome="failed")    # OB-11
        return error(413, "Your data is too large to download here. Please write to info@coresync.me.",
                     code="EXPORT_TOO_LARGE")
    except Exception:
        count("privacy_requests_total", kind="export", outcome="failed")
        raise
    count("privacy_requests_total", kind="export", outcome="completed")
    count("domain_events_total", event="data_exported")
    return Response(payload, mimetype="application/zip", headers={
        "Content-Disposition": f'attachment; filename="{filename}"',
        "Cache-Control": "no-store",
    })


def _google_binding(google_user):
    """SF-046: a Google sign-up is bound to that Google account (`sub`) from the start."""
    return {"google_sub": google_user["sub"]} if google_user else {}


def verify_google_signup(credential):
    """(google_user, None) for a valid Google ID token with a verified email, else (None, error response)."""
    if not isinstance(credential, str) or not credential:
        return None, error(400, "Google credential is required.", code="GOOGLE_CREDENTIAL_REQUIRED")
    try:
        google_user = verify_google_id_token(credential, current_app.config["google_client_id"])
    except ValueError:
        return None, error(401, "Invalid Google credential.", code="INVALID_GOOGLE_CREDENTIAL")
    if not google_user.get("email_verified") or not google_user.get("email"):
        return None, error(401, "Google account email is not verified.", code="GOOGLE_EMAIL_UNVERIFIED")
    return google_user, None
