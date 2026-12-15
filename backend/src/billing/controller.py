"""Billing API (plan 10 §10.3): plans, Checkout and Portal sessions, subscription status, Stripe webhook."""
import json
import logging
from typing import Annotated, Literal, Optional

from flask import Blueprint, current_app, g, request
from pydantic import BaseModel, ConfigDict, StringConstraints

from billing import catalog, service, stripe_api
from db.connection import get_db
from decorator.returns_json import returns_json
from decorator.token_required import token_required
from rbac.service import settings as rbac_settings
from util.http import dumps, error, json_body
from util.json_util import custom_json_util
from util.rate_limit import rate_limit

bp = Blueprint("billing", __name__)
log = logging.getLogger(__name__)

Coupon = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=64)]


class CheckoutRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    plan: Literal["advanced", "premium"]
    interval: Literal["month", "year"]
    currency: Optional[Literal["eur", "usd"]] = None
    coupon: Optional[Coupon] = None
    # E-10.06 / B-097: optional. The 14-day right of withdrawal can't be waived for a subscription (a digital service:
    # Directive 2011/83 art. 14(3), 16(a); CJEU, Sky Österreich, 2026). Asking for the plan to start during that period
    # means a withdrawal within it is charged for the days used; without the request it's refunded in full.
    immediate_start: bool = False


def _app_url():
    return current_app.config.get("app_base_url", "http://localhost:3000").rstrip("/")


def enabled():
    """BILLING_ENABLED: whether paid plans are sold at all (beta: off)."""
    return bool(current_app.config.get("billing_enabled"))


def _disabled():
    return error(503, "Paid plans aren't on sale yet.", code="BILLING_DISABLED")


def _unavailable():
    return error(503, "Payments aren't available right now. Please try again later.", code="BILLING_UNAVAILABLE")


def _billing_error(exc):
    return error(exc.status, str(exc), code=exc.code)


@bp.route("/billing/plans", methods=["GET"])
@rate_limit(120, 60, "billing_plans")
@returns_json
def list_plans():
    """Plans for the pricing page: prices per interval and currency (minor units, VAT included) and each plan's
    features; `free` is the default role. `enabled` is BILLING_ENABLED; `available` (plans can be bought) also needs
    Stripe configured and synced. Prices are listed either way ("Coming soon!" while not available)."""
    db = get_db()
    plans = service.catalog_plans(db)
    default_role = rbac_settings(db)["default_role"]
    free = db.roles.find_one({"_id": default_role}, {"name": 1, "features": 1}) or {}
    body = {
        "enabled": enabled(), "available": enabled() and service.catalog_synced(db) and stripe_api.configured(),
        "primary_currency": catalog.PRIMARY_CURRENCY, "currencies": list(catalog.CURRENCIES),
        "intervals": list(catalog.INTERVALS), "vat_included": True,
        "free": {"id": default_role, "name": free.get("name") or default_role, "features": free.get("features") or {}},
        "plans": plans,
    }
    return json.dumps(body), 200, {"Cache-Control": "public, max-age=300"}


@bp.route("/billing/checkout-session", methods=["POST"])
@rate_limit(20, 3600, "billing_checkout")
@returns_json
@token_required
def checkout_session():
    """A Stripe Checkout page for a new subscription: `{url}` to redirect to. The plan starts only when Stripe's
    webhook confirms it, never from the redirect back."""
    if not enabled():
        return _disabled()
    data = CheckoutRequest(**json_body())
    if not stripe_api.configured():
        return _unavailable()
    try:
        session = service.create_checkout(get_db(), g.current_user, data.plan, data.interval, app_url=_app_url(),
                                          currency=data.currency, coupon=data.coupon,
                                          immediate_start=data.immediate_start)
    except service.BillingError as exc:
        return _billing_error(exc)
    except stripe_api.StripeError:
        log.exception("billing: checkout session failed")
        return _unavailable()
    return dumps(session)


@bp.route("/billing/portal-session", methods=["POST"])
@rate_limit(30, 3600, "billing_portal")
@returns_json
@token_required
def portal_session():
    """A Stripe Customer Portal page: payment method, invoices, plan change, cancel or resume. `{url}`."""
    if not enabled():
        return _disabled()
    if not stripe_api.configured():
        return _unavailable()
    try:
        session = service.create_portal(get_db(), g.current_user["_id"], app_url=_app_url())
    except service.BillingError as exc:
        return _billing_error(exc)
    except stripe_api.StripeError:
        log.exception("billing: portal session failed")
        return _unavailable()
    return dumps(session)


@bp.route("/users/<user_id>/subscription", methods=["GET"])
@returns_json
@token_required
def get_subscription(user_id):
    """The user's subscription: `status` (none, trialing, active, past_due, canceled, unpaid, …), plan, interval,
    renewal / trial end, `cancel_at_period_end`, and `role_active` (the plan's role is in force)."""
    body = service.subscription_view(get_db(), user_id)
    return json.dumps(body, default=custom_json_util), 200, {"Cache-Control": "no-store"}


@bp.route("/billing/webhook", methods=["POST"])
@rate_limit(600, 60, "billing_webhook")
@returns_json
def stripe_webhook():
    """Stripe events (signed with STRIPE_WEBHOOK_SECRET; no token, no cookie). The event id is stored first, so a
    redelivery is a no-op; the work runs in a job with the subscription's current state read from Stripe."""
    payload = request.get_data(cache=False)
    try:
        stripe_api.verify_signature(payload, request.headers.get("Stripe-Signature"),
                                    stripe_api.webhook_secret(current_app.config))
    except stripe_api.SignatureError as exc:
        log.warning("billing: rejected webhook: %s", exc)
        return error(400, "Invalid signature.", code="INVALID_SIGNATURE")
    try:
        event = json.loads(payload)
    except ValueError:
        return error(400, "Invalid payload.", code="BAD_REQUEST")
    if not isinstance(event, dict) or not isinstance(event.get("id"), str) or not event["id"].startswith("evt_"):
        return error(400, "Invalid payload.", code="BAD_REQUEST")
    db = get_db()
    if not service.record_event(db, event):
        return dumps({"received": True, "duplicate": True})
    from jobs.billing import schedule_event
    schedule_event(event["id"])
    return dumps({"received": True})
