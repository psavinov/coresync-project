from analytics import track
import bcrypt
from flask import Blueprint, g
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

from auth.sessions import create_session, revoke_all_sessions
from auth.tokens import issue_token
from db.connection import get_db
from db.model.user import User, UserUpdate
from decorator.returns_json import returns_json
from decorator.token_required import token_required
from util.http import error, json_body, not_found
from util.passwords import password_problem
from auth.verification import send_verification_email
from auth.security_alerts import remember_device
from auth.auth_controller import user_json_with_flags
from auth.consents import record_consent, record_signup_consents
from util.rate_limit import rate_limit
from util.bot_protection import FAILURE_MESSAGE, check_human
from util.users import find_user_by_email, normalize_email

bp = Blueprint("user", __name__)

# Fields a client may provide at signup; everything else is server-controlled (BE-15).
SIGNUP_FIELDS = ("name", "email", "password", "date_of_birth", "gender", "age_range",
                 "location", "agreed_with_terms", "subscribed_to_news", "language", "theme")
EMAIL_TAKEN = "User with this email already exists, please login instead."
OWNED_COLLECTIONS = ("notifications", "actions", "goals", "values")


@bp.route("/users", methods=["POST"])
@rate_limit(5, 60, "signup")
@returns_json
def create_user():
    body = json_body()
    if check_human(body):
        return error(400, FAILURE_MESSAGE)

    user_json = {k: body[k] for k in SIGNUP_FIELDS if k in body}
    user_json["email"] = normalize_email(user_json.get("email"))
    if find_user_by_email(user_json["email"]):
        return error(400, EMAIL_TAKEN)

    password = user_json.get("password")
    if not isinstance(password, str) or not password:
        return error(400, "Password is required.")
    problem = password_problem(password, (user_json.get("name"), user_json.get("email")))
    if problem:
        return error(400, problem)
    if user_json.get("agreed_with_terms") is not True:
        return error(400, "You must agree with terms and conditions.")

    user_json["password"] = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
    # The source is decided by how the user authenticates, never by the client (BE-15).
    user_json.update(source="CORESYNC", email_verified=False, token_version=0)

    user = User(**user_json)
    user_bson = user.to_bson()
    user_bson["_id"] = user.id
    try:
        get_db().users.insert_one(user_bson)
    except DuplicateKeyError:
        return error(400, EMAIL_TAKEN)

    record_signup_consents(user.id, user_bson.get("subscribed_to_news"))   # I-13.10
    user_bson = get_db().users.find_one({"_id": user.id})
    send_verification_email(user_bson)
    remember_device(user.id)                 # the sign-up device is known, not "new"
    track("user_signed_up", {"method": "password"}, user_id=user.id, locale=user_bson.get("language"))
    session = create_session(user_bson)
    user.token = issue_token(user_bson, session_id=session["_id"])
    return user_json_with_flags(user, user_bson)


@bp.route("/users/<user_id>", methods=["PATCH"])
@returns_json
@token_required
def update_user(user_id):
    update = UserUpdate(**json_body()).to_update_bson()
    previous_news = (g.current_user or {}).get("subscribed_to_news")

    if "email" in update:
        update["email"] = normalize_email(update["email"])
        existing = find_user_by_email(update["email"])
        if existing and existing["_id"] != user_id:
            return error(400, EMAIL_TAKEN)
        current = get_db().users.find_one({"_id": user_id}) or {}
        if normalize_email(current.get("email")) != update["email"]:
            update["email_verified"] = False

    try:
        updated_user = get_db().users.find_one_and_update(
            {"_id": user_id}, {"$set": update}, return_document=ReturnDocument.AFTER)
    except DuplicateKeyError:
        return error(400, EMAIL_TAKEN)
    if updated_user is None:
        return not_found("User")
    if update.get("email_verified") is False:
        send_verification_email(updated_user)       # confirm the new address
    if "subscribed_to_news" in update and update["subscribed_to_news"] != previous_news:
        record_consent(user_id, "marketing", update["subscribed_to_news"], source="settings")

    return user_json_with_flags(User(**updated_user), updated_user)


@bp.route("/users/<user_id>", methods=["DELETE"])
@returns_json
@token_required
def delete_user(user_id):
    # BE-08: remove the account first so a failure part-way never leaves a user
    # without data; then cascade to everything the user owns.
    removed = get_db().users.find_one_and_delete({"_id": user_id})
    if removed is None:
        return not_found("User")
    for collection in OWNED_COLLECTIONS:
        get_db()[collection].delete_many({"user_id": user_id})
    revoke_all_sessions(user_id)

    return User(**removed).to_json()
