"""Email verification (plans/11 I-05.05)."""
from analytics import track
import json

from flask import Blueprint, current_app

from auth.email_tokens import consume_token, create_token
from db.connection import get_db
from decorator.returns_json import returns_json
from decorator.token_required import token_required
from email_delivery.outbox import send_email_later
from util.http import error, json_body
from util.rate_limit import rate_limit
from util.users import normalize_email

bp = Blueprint("verification", __name__)

INVALID_LINK = "This link is invalid or has expired. Request a new one from the app."


def app_link(path):
    return current_app.config.get("app_base_url", "http://localhost:3000").rstrip("/") + path


def send_verification_email(user_doc):
    """Email a fresh verification link to the user's current address."""
    raw = create_token(user_doc["_id"], "verify_email", data={"email": normalize_email(user_doc["email"])})
    send_email_later("verify_email", user_doc["email"], user_doc.get("language") or "en",
                     {"name": user_doc.get("name") or "", "link": app_link(f"/verify-email?token={raw}")})


@bp.route("/auth/verify-email", methods=["POST"])
@rate_limit(10, 60, "verify_email")
@returns_json
def verify_email():
    """Public: the link may be opened in another browser than the one that's logged in."""
    doc = consume_token(json_body().get("token"), "verify_email")
    if doc is None:
        return error(400, INVALID_LINK, code="INVALID_LINK")
    user = get_db().users.find_one({"_id": doc["user_id"]})
    # The link only verifies the address it was sent to.
    if user is None or normalize_email(user.get("email")) != doc["data"].get("email"):
        return error(400, INVALID_LINK, code="INVALID_LINK")
    get_db().users.update_one({"_id": user["_id"]}, {"$set": {"email_verified": True},
                                                     "$unset": {"email_status": ""}})   # I-11.12: banner off
    track("email_verified", user_id=user["_id"])
    return json.dumps({"email_verified": True})


@bp.route("/auth/verify-email/resend", methods=["POST"])
@rate_limit(3, 600, "verify_email_resend")
@returns_json
@token_required
def resend_verification():
    from flask import g
    user = g.current_user
    if not user.get("email_verified"):
        send_verification_email(user)
    return json.dumps({"email_verified": bool(user.get("email_verified")), "sent": not user.get("email_verified")})
