"""The `social` rollout flag guards the social API too, not only the SPA's menu (BR-17).

While the flag is off for a user (the beta default until the matching DPIA is signed off, E-13.06) Discover,
invites, contacts and chat answer 404 `SOCIAL_OFF`: nobody can be matched or messaged by calling the API directly.
Blocking and reporting stay available (safety), and so do the Social & privacy settings, which only say what the
user shares. Turn it on per cohort or for everyone with `PATCH /api/v1/admin/flags/social`.
"""
from functools import wraps

from flask import g

from flags.service import is_enabled
from util.http import error

FLAG = "social"
MESSAGE = "Community isn't available yet."


def social_rollout(fn):
    """Put under `@token_required`: answers 404 while the `social` flag is off for the current user."""
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not is_enabled(FLAG, getattr(g, "current_user", None)):
            return error(404, MESSAGE, code="SOCIAL_OFF")
        return fn(*args, **kwargs)
    return wrapper
