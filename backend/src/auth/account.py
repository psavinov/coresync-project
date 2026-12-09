"""Account security endpoints: change password, active sessions (plans/11 I-05.07, I-05.08)."""
import json

from flask import Blueprint, g

from auth.password_reset import set_password
from auth.sessions import end_sessions
from auth.tokens import authenticate
from db.connection import get_db
from decorator.returns_json import returns_json
from decorator.recent_auth import requires_recent_auth
from decorator.token_required import token_required
from util.http import error, json_body
from util.logging_setup import security_event
from util.passwords import password_problem, problem_code, verify_password
from util.rate_limit import rate_limit
from util.time_util import iso_utc

bp = Blueprint("account", __name__)

NO_PASSWORD = "Your account signs in with Google. Use \"Forgot your password?\" to set a password."


def _current_session_id():
    _, claims = authenticate(with_claims=True)
    return claims.get("sid")


@bp.route("/users/<user_id>/password", methods=["POST"])
@rate_limit(5, 600, "change_password")
@returns_json
@requires_recent_auth(password_field="current_password")   # I-13.06: the current password is the re-auth
def change_password(user_id):
    body = json_body()
    current, new = body.get("current_password"), body.get("new_password")
    user = g.current_user
    if not user.get("password"):
        return error(400, NO_PASSWORD, code="NO_PASSWORD")
    if not verify_password(current, user["password"]):
        return error(400, "Your current password is incorrect.", code="WRONG_PASSWORD")
    if not isinstance(new, str) or not new:
        return error(400, "New password is required.", code="PASSWORD_REQUIRED")
    if new == current:
        return error(400, "Choose a password different from the current one.", code="PASSWORD_UNCHANGED")
    problem = password_problem(new, (user.get("name"), user.get("email")))
    if problem:
        return error(400, problem, code=problem_code(problem))

    session_id = _current_session_id()
    set_password(user, new, keep_session_id=session_id)
    security_event("password_changed", user_id)
    # Old access tokens are now invalid; hand this device a fresh one for its session.
    from auth.auth_controller import session_response
    session = get_db().sessions.find_one({"_id": session_id}) if session_id else None
    fresh_user = get_db().users.find_one({"_id": user_id})
    return session_response(fresh_user, session=session)


def _session_json(doc, current_id):
    return {
        "id": doc["_id"],
        "created_at": iso_utc(doc["created_at"]),
        "last_used_at": iso_utc(doc.get("last_used_at") or doc["created_at"]),
        "user_agent": doc.get("user_agent") or "",
        "current": doc["_id"] == current_id,
    }


@bp.route("/users/<user_id>/sessions", methods=["GET"])
@returns_json
@token_required
def list_sessions(user_id):
    current_id = _current_session_id()
    docs = get_db().sessions.find({"user_id": user_id}).sort("last_used_at", -1)
    return json.dumps([_session_json(d, current_id) for d in docs])


@bp.route("/users/<user_id>/sessions/<session_id>", methods=["DELETE"])
@returns_json
@token_required
def revoke_session(user_id, session_id):
    current_id = _current_session_id()
    if not get_db().sessions.find_one({"_id": session_id, "user_id": user_id}, {"_id": 1}):
        return error(404, "Session not found.")
    security_event("session_revoked", user_id, current=session_id == current_id)
    end_sessions(user_id, [session_id])   # I-08.03 / SF-002: that device's stream closes and its pushes stop
    return json.dumps({"revoked": session_id, "current": session_id == current_id})
