"""Enforcing entitlements in controllers (I-07.06, plans/07 §7.5).

    @bp.route("/social/invites", methods=["POST"])
    @returns_json
    @token_required
    @requires_feature("social.enabled")        # 403 {code: FEATURE_NOT_AVAILABLE, feature}
    def send_invite():
        check_limit("social.invites_per_week", usage=lambda uid: count_invites_since(uid, week_start()))
        ...

    @uses_quota("suggestions.requests_per_day")  # counter-based: 403 {code: LIMIT_REACHED, feature, limit, resets_at}

* `requires_feature(key)`: a bool feature must be enabled. Put it below `@token_required` (it reads `g.current_user`).
* `check_limit(key, usage=…, amount=1)`: inside a handler, before creating something. With `usage` (a callable taking
  the user id and returning the current count) the source data is counted; without it the feature must have a
  `period` and a usage counter is consumed atomically. Raises `Denied`, which the app turns into the 403.
* `uses_quota(key)`: decorator form of the counter-based check (each call counts, even if the handler then fails).
* `limit_error(...)` / `feature_error(...)`: the same 403 bodies for handlers that prefer returning them.

`resets_at` is the ISO time the period ends for rate limits, `null` for totals (e.g. `values.max`).
Only the backend enforces; the frontend mirrors with `GET /me/entitlements` (I-07.12).
"""
import logging
from functools import wraps

from flask import g

from rbac import usage as counters
from rbac.features import LABELS, spec
from rbac.service import entitlements
from rbac.upgrades import hint
from util.http import error
from util.logging_setup import security_event
from util.time_util import iso_utc, utcnow


class Denied(Exception):
    """Raised by check_limit / requires_feature helpers; carries the `(json, status)` response."""

    def __init__(self, response):
        super().__init__(response[0])
        self.response = response


def feature_message(feature, upgrade=None):
    """B-079: "Webhooks: available on Premium." / "Webhooks: not included in your plan." (generic without a label)."""
    label = LABELS.get(feature)
    if not label:
        return "This feature isn't available on your plan."
    if upgrade and upgrade.get("plan_name"):
        return f"{label}: available on {upgrade['plan_name']}."
    return f"{label}: not included in your plan."


def feature_error(feature, upgrade=None):
    """403 body; `upgrade` = {plan, plan_name} of the smallest plan that has it (I-07.13), or null."""
    return error(403, feature_message(feature, upgrade), code="FEATURE_NOT_AVAILABLE", feature=feature,
                 upgrade=upgrade)


def limit_error(feature, limit, resets_at=None, upgrade=None):
    """403 body; `upgrade` = {plan, plan_name, limit} of the smallest plan that allows more (I-07.13), or null."""
    return error(403, "You've reached the limit for your plan.", code="LIMIT_REACHED", feature=feature, limit=limit,
                 resets_at=iso_utc(resets_at) if resets_at else None, upgrade=upgrade)


def _user_id():
    user = getattr(g, "current_user", None)
    if not user:
        raise RuntimeError("RBAC checks need an authenticated user: put them below @token_required")
    return user["_id"]


def _db():
    from db.connection import get_db
    return get_db()


def require_enabled(feature):
    """Raise Denied unless the current user has bool `feature`."""
    user_id = _user_id()
    if not entitlements(user_id).enabled(feature):
        security_event("feature_denied", user_id, level=logging.INFO, feature=feature)
        raise Denied(feature_error(feature, hint(user_id, feature)))


def requires_feature(feature, unless=None):
    """403 FEATURE_NOT_AVAILABLE unless the user's plan has `feature`. `unless(*args, **kwargs)` (the view's
    arguments) may grant a narrow exception, e.g. the first-run wizard's action ideas on Free (B-054)."""
    if spec(feature)["type"] != "bool":
        raise ValueError(f"{feature} is a limit; use check_limit")

    def wrap(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            if unless is None or not unless(*args, **kwargs):
                try:
                    require_enabled(feature)
                except Denied as exc:
                    return exc.response
            return f(*args, **kwargs)
        return decorated
    return wrap


def check_limit(feature, usage=None, amount=1, now=None):
    """Raise Denied when `amount` more would go over the user's limit. Returns the limit (None = unlimited)."""
    entry = spec(feature)
    if entry["type"] != "limit":
        raise ValueError(f"{feature} is a bool; use requires_feature")
    user_id = _user_id()
    limit = entitlements(user_id).limit(feature)
    now = now or utcnow()
    if usage is not None:
        if limit is None:
            return None
        resets_at = counters.period_bounds(entry["period"], now)[1] if entry.get("period") else None
        if usage(user_id) + amount > limit:
            security_event("limit_reached", user_id, level=logging.INFO, feature=feature, limit=limit)
            raise Denied(limit_error(feature, limit, resets_at, hint(user_id, feature)))
        return limit
    allowed, _, resets_at = counters.consume(_db(), user_id, feature, limit, amount, now)
    if not allowed:
        security_event("limit_reached", user_id, level=logging.INFO, feature=feature, limit=limit)
        raise Denied(limit_error(feature, limit, resets_at, hint(user_id, feature)))
    return limit


def uses_quota(feature, amount=1):
    if not spec(feature).get("period"):
        raise ValueError(f"{feature} has no period; call check_limit(usage=…) in the handler")

    def wrap(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            try:
                check_limit(feature, amount=amount)
            except Denied as exc:
                return exc.response
            return f(*args, **kwargs)
        return decorated
    return wrap
