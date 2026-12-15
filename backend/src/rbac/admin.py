"""Gate for staff endpoints under `/api/v1/admin/*` (I-07.09, plans/07 §7.6). Replaced the interim `ADMIN_EMAILS`
check (removed `decorator/staff_required.py`).

    @bp.route("/api/v1/admin/roles", methods=["GET"])
    @returns_json
    @admin_required()                       # or admin_required("moderation.access") for moderator tools
    def list_roles(): ...                   # g.current_user is set

In this order, so a refusal reveals as little as possible:

1. optional `ADMIN_IP_ALLOWLIST` (comma-separated IPs/CIDRs; empty = any): other clients get 403;
2. a valid access token (401) whose user has the bool feature (`admin.access` by default): else 403 Forbidden and
   security event `admin_denied`;
3. two-step verification (I-13.05): the account has MFA on **and** the token comes from a session whose login (or
   last re-authentication) passed the second factor (`mfa` claim); else 401 `MFA_REQUIRED` with `reason`
   "enrol" (turn it on) or "login" (log in again with the code);
4. a login within the last 15 minutes (401 `REAUTH_REQUIRED`, I-07.08);
5. a stricter rate limit, per staff user across every admin endpoint (`ADMIN_RATE_LIMIT` per minute, 429);
6. an `admin.call` entry in `audit_log` for **every** call, reads included (`target_id` = "METHOD /path"; query
   parameters with personal data, such as `email`, are recorded as "[redacted]", SF-043).
   Handlers that change something add their own entry (`role.create`, `role.update`, …) with before/after.
"""
import ipaddress
import logging
from functools import wraps

from flask import current_app, g, request

from auth.mfa import is_enabled as mfa_enabled
from auth.tokens import AuthError, authenticate
from decorator.recent_auth import DEFAULT_MINUTES, is_recent, reauth_error
from rbac import audit
from rbac.features import spec
from rbac.service import entitlements
from util import rate_limit
from util.http import error
from util.logging_setup import security_event

ADMIN_RATE_LIMIT = 60
# SF-043: query parameters that carry personal data and never go into the `admin.call` entry (the handler records
# what it needs by user id). Only whether one was sent is kept.
PERSONAL_ARGS = ("email",)          # calls per minute per staff user, all admin endpoints together
FORBIDDEN = "Current user is not allowed to access the requested resource."
MFA_MESSAGES = {
    "enrol": "Staff accounts need two-step verification: turn it on in your security settings.",
    "login": "Log in again with your authenticator code to use staff tools.",
}


def allowlist(config):
    """Parsed `admin_ip_allowlist` (list of networks); empty means every address may try."""
    raw = config.get("admin_ip_allowlist") or ""
    items = raw if isinstance(raw, (list, tuple)) else str(raw).split(",")
    return [ipaddress.ip_network(item.strip(), strict=False) for item in items if item and item.strip()]


def ip_allowed(ip, networks):
    if not networks:
        return True
    try:
        address = ipaddress.ip_address(ip or "")
    except ValueError:
        return False
    return any(address in network for network in networks)


def audit_args(args):
    """The query string for the audit entry, personal parameters replaced by "[redacted]" (SF-043)."""
    return {k: ("[redacted]" if k in PERSONAL_ARGS else v) for k, v in args.to_dict().items()}


def actor(user):
    return f"user:{user['_id']}"


def record(db, action, target_type, target_id, before=None, after=None):
    """Audit an admin change made in this request (actor, hashed IP)."""
    return audit.record(db, actor(g.current_user), action, target_type, target_id, before, after,
                        ip=request.remote_addr, secret=current_app.config.get("secret_key"))


def admin_required(feature="admin.access", minutes=DEFAULT_MINUTES):
    if spec(feature)["type"] != "bool":
        raise ValueError(f"{feature} must be a bool feature")

    def wrap(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            if not ip_allowed(request.remote_addr, allowlist(current_app.config)):
                security_event("admin_denied", None, level=logging.WARNING, reason="ip_not_allowed")
                return error(403, FORBIDDEN)
            try:
                user, claims = authenticate(with_claims=True)
            except AuthError as exc:
                return error(401, str(exc))
            if not entitlements(user["_id"]).enabled(feature):
                security_event("admin_denied", user["_id"], level=logging.WARNING, reason="no_permission",
                               feature=feature)
                return error(403, FORBIDDEN)
            if not mfa_enabled(user) or not claims.get("mfa"):      # I-13.05: a stolen password isn't enough
                reason = "enrol" if not mfa_enabled(user) else "login"
                security_event("admin_denied", user["_id"], level=logging.WARNING, reason=f"mfa_{reason}")
                return error(401, MFA_MESSAGES[reason], code="MFA_REQUIRED", reason=reason)
            if not is_recent(claims, minutes):
                return reauth_error(minutes, user["_id"])
            retry_after = rate_limit.hit(("admin", user["_id"]), ADMIN_RATE_LIMIT, 60)
            if retry_after:
                return rate_limit.too_many_requests(retry_after, "admin")
            g.current_user = user
            g.auth_claims = claims
            from db.connection import get_db
            record(get_db(), "admin.call", "endpoint", f"{request.method} {request.path}",
                   after={"args": audit_args(request.args)} if request.args else None)
            return f(*args, **kwargs)
        return decorated
    return wrap
