from functools import wraps

from flask import g

from auth.tokens import AuthError, authenticate
from util.http import error


def token_required(f):
    """401 for any missing/invalid/expired/revoked token, 403 for another user's resources (BE-12)."""
    @wraps(f)
    def decorated(*args, **kwargs):
        try:
            user = authenticate()
        except AuthError as exc:
            return error(401, str(exc))

        if "user_id" in kwargs and user["_id"] != kwargs["user_id"]:
            return error(403, "Current user is not allowed to access the requested resource.")

        g.current_user = user
        return f(*args, **kwargs)

    return decorated
