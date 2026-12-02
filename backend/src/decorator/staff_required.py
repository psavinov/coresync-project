"""Interim staff gate for admin endpoints (plans/11 I-12.12).

Until RBAC lands (I-07.09: `require_permission("admin.*")`), staff are the
accounts whose email is listed in `ADMIN_EMAILS` (comma-separated) **and verified**: otherwise anyone who signs up
first with a listed address would be staff (B-017). An empty list means no one is staff, so admin endpoints are
closed by default.
Replace usages with the RBAC permission check when I-07.09 is done.
"""
from functools import wraps

from flask import current_app, g

from auth.tokens import AuthError, authenticate
from util.http import error
from util.users import normalize_email


def staff_emails(config):
    raw = config.get("admin_emails") or ""
    items = raw if isinstance(raw, (list, tuple)) else str(raw).split(",")
    return {normalize_email(e) for e in items if e and e.strip()}


def staff_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        try:
            user = authenticate()
        except AuthError as exc:
            return error(401, str(exc))
        if not user.get("email_verified") or normalize_email(user.get("email")) not in staff_emails(current_app.config):
            return error(403, "Current user is not allowed to access the requested resource.")
        g.current_user = user
        return f(*args, **kwargs)

    return decorated
