"""Token endpoint for native apps (I-15.09, plans/15 §15.1 "Token transport").

`POST /api/v1/auth/token` with JSON `{"client": "ios" | "android", "grant_type": …}`. The answer is the same as
the browser flow's (profile + short-lived `token`) plus `refresh_token` and `refresh_expires_at` in the body, for
the OS keychain / keystore. No cookie is set and none is read; no CSRF header is needed (nothing ambient is sent).

| grant_type | input | same rules as |
|---|---|---|
| `password` | HTTP Basic email:password | `/auth/login` (throttles; may answer `{mfa_required, mfa_token}`) |
| `mfa` | `mfa_token`, `code` or `recovery_code` | `/auth/mfa` |
| `google` | `credential` (Google ID token) | `/auth/google` |
| `refresh_token` | `refresh_token` | `/auth/refresh`: rotation, and a reused token revokes the session |

`POST /api/v1/auth/token/revoke {"refresh_token"}` ends that session (always 200, RFC 7009).

Sessions made here carry `client` and are refreshed only through this endpoint; browser sessions only through the
cookie. A browser page may not use the endpoint: a request with an `Origin` outside `token_endpoint_origins` (the
Capacitor web views by default) is refused, so a refresh token never lands in an ordinary page's JS.
"""
import json

from flask import Blueprint, current_app, g, request

from api_docs import api_doc
from auth.sessions import MOBILE_CLIENTS, revoke_refresh_token, rotate_session
from auth.tokens import AuthError
from decorator.returns_json import returns_json
from util.http import error, json_body
from util.json_util import custom_json_util
from util.rate_limit import rate_limit

bp = Blueprint("auth_token", __name__)
GRANTS = ("password", "mfa", "google", "refresh_token")
DEFAULT_ORIGINS = ("capacitor://localhost", "ionic://localhost", "https://localhost")


def _origin_problem():
    origin = request.headers.get("Origin")
    allowed = current_app.config.get("token_endpoint_origins") or DEFAULT_ORIGINS
    if origin and origin not in allowed:
        return error(403, "This endpoint is for the CoreSync apps; browsers use the cookie session.",
                     code="ORIGIN_NOT_ALLOWED")
    return None


def _with_refresh(response):
    """Add the refresh token issued during this request to a successful JSON session response."""
    issued = getattr(g, "issued_refresh", None)
    if response.status_code != 200 or issued is None:
        return response
    data = json.loads(response.get_data())
    data.update(json.loads(json.dumps(issued, default=custom_json_util)))
    response.set_data(json.dumps(data))
    response.headers["Cache-Control"] = "no-store"
    return response


@bp.route("/auth/token", methods=["POST"])
@rate_limit(30, 60, "auth_token")
@returns_json
@api_doc(security=[{"basicAuth": []}],
         summary="Sign in or refresh for native apps: the refresh token comes in the body (no cookie)",
         description="Body: `client` (ios | android) and `grant_type` (password with HTTP Basic, mfa, google, "
                     "refresh_token). Answers the session plus `refresh_token` / `refresh_expires_at`. A reused "
                     "refresh token revokes the session. See docs/api/mobile-auth.md.",
         errors={400: {"BAD_REQUEST"}, 401: {"INVALID_CREDENTIALS", "UNAUTHORIZED", "MFA_INVALID", "MFA_EXPIRED"},
                 403: {"ORIGIN_NOT_ALLOWED"}, 429: {"RATE_LIMITED"}})
def token():
    problem = _origin_problem()
    if problem:
        return problem
    body = json_body() if request.data else {}
    client, grant = body.get("client"), body.get("grant_type")
    if client not in MOBILE_CLIENTS:
        return error(400, "client must be ios or android.", code="BAD_REQUEST")
    if grant not in GRANTS:
        return error(400, f"grant_type must be one of {', '.join(GRANTS)}.", code="BAD_REQUEST")
    g.token_client = client

    # The browser views themselves (with their rate limits, throttles and audit events); only the transport differs.
    from auth import auth_controller, mfa
    views = {"password": auth_controller.login, "mfa": mfa.complete_login, "google": auth_controller.google,
             "refresh_token": lambda: returns_json(_refresh)(body.get("refresh_token"))}
    return _with_refresh(current_app.make_response(views[grant]()))


def _refresh(refresh_token):
    from auth.auth_controller import session_response
    try:
        user, session = rotate_session(refresh_token)
    except AuthError as exc:
        return error(401, str(exc))
    return session_response(user, session)


@bp.route("/auth/token/revoke", methods=["POST"])
@rate_limit(30, 60, "auth_token_revoke")
@returns_json
@api_doc(security=[], summary="Native-app logout: end the session of a refresh token (always 200)")
def revoke():
    problem = _origin_problem()
    if problem:
        return problem
    body = json_body() if request.data else {}
    revoke_refresh_token(body.get("refresh_token"))
    return json.dumps({"message": "Logged out."})
