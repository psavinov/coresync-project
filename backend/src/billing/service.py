"""Billing (plan 10 §10.3): Stripe customers, Checkout and Portal sessions, webhook processing, plan roles.

Collections:

* `billing_customers` `{_id: user_id, stripe_customer_id, email, trial_used, created_at}`: created lazily at the
  first checkout.
* `subscriptions` `{_id: stripe_subscription_id, user_id, customer_id, plan, interval, price_id, status,
  current_period_end, cancel_at_period_end, cancel_at, trial_end, currency, updated_at}`: our copy for the UI.
* `billing_events` `{_id: stripe_event_id, type, object_id, received_at, processed_at, error, attempts}`: webhook
  idempotency + audit, no payload (the job reads current state from Stripe), TTL 1 year.
* `plans_catalog` / `billing_settings`: written by `scripts/stripe_sync.py`.
* `trial_claims` `{_id: HMAC(SECRET_KEY, normalised email), claimed_at, expires_at}` (SF-042): an address that had
  the free trial gets no second one after deleting the account and signing up again. Only the keyed hash is kept (no
  user id, nothing that links it to the erased account), TTL TRIAL_CLAIM_KEEP_DAYS (docs/privacy/retention.md).

Payment reversals (SF-042): a charge refunded in full or a dispute lost cancels the customer's running subscriptions at
Stripe and ends the billing role now (a partial refund, e.g. a proportional withdrawal, changes nothing). A dispute
opened is logged as a warning and flagged on `billing_customers.disputes` (Stripe also emails the account owner).

Entitlements change only here, from Stripe's own state (never from the Checkout redirect): an active or trialing
subscription holds the plan's role with `source: "billing"` until `current_period_end` + GRACE_DAYS; `past_due`
keeps the role it has (the grace) and sends a dunning email. At a renewal Stripe moves the period on while the
subscription is still `active` and the new invoice isn't paid yet: the role is then held only to the start of the new
period + GRACE_DAYS (what was paid for), and extended once the invoice is paid; `canceled` / `unpaid` / `incomplete_expired` end it.
A role an admin granted by hand (`source: "manual"`) is never changed by billing.
"""
import datetime
import hashlib
import hmac
import logging

from pymongo.errors import DuplicateKeyError

from billing import catalog, stripe_api
from rbac import assignments
from util.time_util import UTC, utcnow

log = logging.getLogger(__name__)

CUSTOMERS = "billing_customers"
SUBSCRIPTIONS = "subscriptions"
EVENTS = "billing_events"
CATALOG = "plans_catalog"
SETTINGS = "billing_settings"
SETTINGS_ID = "stripe"
EVENT_KEEP_DAYS = 365
TRIAL_CLAIMS = "trial_claims"
TRIAL_CLAIM_KEEP_DAYS = 3 * 365
ACTOR = "billing:stripe"

ENTITLED = ("active", "trialing")
GRACE = ("past_due",)
ENDED = ("canceled", "unpaid", "incomplete_expired", "paused")
CURRENT = ENTITLED + GRACE            # a user with one of these can't start another checkout
HANDLED_EVENTS = (
    "checkout.session.completed", "customer.subscription.created", "customer.subscription.updated",
    "customer.subscription.deleted", "customer.subscription.paused", "customer.subscription.resumed",
    "customer.subscription.trial_will_end", "invoice.paid", "invoice.payment_failed",
    "charge.refunded", "charge.dispute.created", "charge.dispute.closed",           # SF-042
)


class BillingError(RuntimeError):
    """A request the user can't make now: `code` for the API error, `status` its HTTP status."""

    def __init__(self, message, code, status=400):
        super().__init__(message)
        self.code, self.status = code, status


def _ts(value):
    return datetime.datetime.fromtimestamp(int(value), UTC).replace(tzinfo=None) if value else None


def _id(value):
    """A Stripe reference that may be an id or an expanded object."""
    return value.get("id") if isinstance(value, dict) else value


# ---------------------------------------------------------------- catalogue

def catalog_plans(db):
    """Every plan we sell, smallest first, with the role's rank and features (the comparison table). Prices come from
    `catalog.PLANS` (what `stripe_sync` puts into Stripe), so the plans page lists them even before the sync or while
    billing is off (the beta); `catalog_synced` says whether they can be bought."""
    roles = {doc["_id"]: doc for doc in db.roles.find({}, {"name": 1, "rank": 1, "features": 1})}
    plans = []
    for plan_id, spec in catalog.PLANS.items():
        role = roles.get(spec["role"]) or {}
        plans.append({
            "id": plan_id, "role": spec["role"], "name": role.get("name") or plan_id,
            "rank": role.get("rank") or 0, "trial_days": spec.get("trial_days") or 0,
            "prices": {interval: {"amounts": dict(amounts), "lookup_key": catalog.lookup_key(plan_id, interval)}
                       for interval, amounts in spec["prices"].items()},
            "features": role.get("features") or {},
        })
    plans.sort(key=lambda plan: (plan["rank"], plan["id"]))
    return plans


def catalog_synced(db):
    """The catalogue is in Stripe (`scripts.stripe_sync` ran): every plan has its prices there."""
    return db[CATALOG].count_documents({"_id": {"$in": list(catalog.PLANS)}, "active": True}) == len(catalog.PLANS)


def _price(db, plan, interval):
    doc = db[CATALOG].find_one({"_id": plan, "active": True})
    price = ((doc or {}).get("prices") or {}).get(interval) or {}
    if not price.get("price_id"):
        raise BillingError(f"The {plan} plan isn't available {interval}ly.", "PLAN_NOT_AVAILABLE")
    return doc, price


def _settings(db):
    return db[SETTINGS].find_one({"_id": SETTINGS_ID}) or {}


# ---------------------------------------------------------------- customers and sessions

def _customer_exists(customer_id, config):
    try:
        customer = stripe_api.call("GET", f"/v1/customers/{customer_id}", config=config)
    except stripe_api.StripeError as exc:
        if exc.status == 404:
            return False
        raise
    return not customer.get("deleted")


def ensure_customer(db, user, config=None):
    """The user's Stripe customer id, creating the customer on first use, or again when the stored one was deleted
    in Stripe (B-099: from the dashboard, or with a test clock); the trial already used stays used."""
    doc = db[CUSTOMERS].find_one({"_id": user["_id"]})
    stale = None
    if doc and doc.get("stripe_customer_id"):
        if _customer_exists(doc["stripe_customer_id"], config):
            return doc["stripe_customer_id"]
        stale = doc["stripe_customer_id"]
        log.warning("billing: Stripe customer %s of user %s is gone; creating a new one", stale, user["_id"])
    customer = stripe_api.call("POST", "/v1/customers", {
        "email": user.get("email"), "name": user.get("name") or None,
        "preferred_locales": [user["language"]] if user.get("language") in ("en", "es", "ru") else None,
        "metadata": {"user_id": user["_id"]},
    }, idempotency_key=f"coresync-customer-{user['_id']}" + (f"-after-{stale}" if stale else ""), config=config)
    if stale:
        db[CUSTOMERS].update_one({"_id": user["_id"], "stripe_customer_id": stale}, {
            "$set": {"stripe_customer_id": customer["id"], "updated_at": utcnow()},
            "$addToSet": {"replaced_customer_ids": stale}})
    else:
        db[CUSTOMERS].update_one({"_id": user["_id"]}, {"$setOnInsert": {
            "stripe_customer_id": customer["id"], "email": user.get("email"), "trial_used": False,
            "created_at": utcnow()}}, upsert=True)
    return db[CUSTOMERS].find_one({"_id": user["_id"]})["stripe_customer_id"]


# ---------------------------------------------------------------- one trial per address (SF-042)

def _claim_ids(email):
    from flask import current_app, has_app_context
    from util.users import normalize_email
    address = normalize_email(email or "")
    if not address:
        return []
    if not has_app_context():     # the API, worker and scheduler all run in one; only bare scripts don't
        log.warning("billing: no app context, trial claim not checked or recorded")
        return []
    keys = [current_app.config.get(name) for name in ("secret_key", "secret_key_previous")]
    return [hmac.new(key.encode(), f"trial-claim:{address}".encode(), hashlib.sha256).hexdigest()
            for key in keys if key]


def trial_claimed(db, email):
    """An account with this address already had the free trial (this one, or one deleted since)."""
    ids = _claim_ids(email)
    return bool(ids) and db[TRIAL_CLAIMS].count_documents({"_id": {"$in": ids}}, limit=1) > 0


def claim_trial(db, email, now=None):
    ids = _claim_ids(email)
    if not ids:
        return
    now = now or utcnow()
    db[TRIAL_CLAIMS].update_one({"_id": ids[0]}, {"$setOnInsert": {
        "claimed_at": now, "expires_at": now + datetime.timedelta(days=TRIAL_CLAIM_KEEP_DAYS)}}, upsert=True)


def current_subscription(db, user_id):
    """The user's subscription that still counts (active, trialing, past due), newest first; else the latest one."""
    docs = list(db[SUBSCRIPTIONS].find({"user_id": user_id}).sort("updated_at", -1))
    for doc in docs:
        if doc.get("status") in CURRENT:
            return doc
    return docs[0] if docs else None


def _promotion_code(code, config):
    found = stripe_api.call("GET", "/v1/promotion_codes", {"code": code, "active": True, "limit": 1}, config=config)
    data = found.get("data") or []
    if not data:
        raise BillingError("That code isn't valid.", "COUPON_INVALID")
    return data[0]["id"]


def create_checkout(db, user, plan, interval, *, app_url, currency=None, coupon=None, immediate_start=False,
                    config=None, now=None):
    """A Stripe Checkout Session for a new subscription; returns {"url", "id"}."""
    now = now or utcnow()
    existing = current_subscription(db, user["_id"])
    if existing and existing.get("status") in CURRENT:
        raise BillingError("You already have a subscription: change it from Manage billing.", "ALREADY_SUBSCRIBED",
                           409)
    doc, price = _price(db, plan, interval)
    customer_id = ensure_customer(db, user, config)
    customer_doc = db[CUSTOMERS].find_one({"_id": user["_id"]}) or {}
    line_item = {"price": price["price_id"], "quantity": 1}
    # B-097: what a withdrawal within 14 days of buying costs: the days used if the buyer asked to start now
    # (consent recorded with its time), nothing otherwise. Refunds are made from the Stripe dashboard (docs/billing.md).
    metadata = {"user_id": user["_id"], "plan": plan, "withdrawal_refund": "proportional" if immediate_start else "full"}
    if immediate_start:
        metadata["immediate_start_requested_at"] = now.replace(microsecond=0).isoformat() + "Z"
    subscription_data = {"metadata": metadata}
    trial_days = doc.get("trial_days") or 0
    if trial_days and not customer_doc.get("trial_used") and not trial_claimed(db, user.get("email")):
        subscription_data["trial_period_days"] = trial_days   # with a card: converts to paid unless cancelled
    params = {
        "mode": "subscription",
        "customer": customer_id,
        "client_reference_id": user["_id"],
        "line_items": [line_item],
        "subscription_data": subscription_data,
        "automatic_tax": {"enabled": True},                 # E-10.03: Stripe Tax, from the billing address
        # B-099: we are the seller (Spanish autónomo, Stripe Tax). Newer Stripe accounts default Checkout to Managed
        # Payments (Stripe as merchant of record), which also refuses custom_text: switched off explicitly.
        "managed_payments": {"enabled": False},
        "billing_address_collection": "required",           # the address is the evidence of where the customer is
        "customer_update": {"address": "auto", "name": "auto"},
        "locale": user.get("language") if user.get("language") in ("en", "es", "ru") else "auto",
        "success_url": f"{app_url}/billing/success?session_id={{CHECKOUT_SESSION_ID}}",
        "cancel_url": f"{app_url}/pricing?checkout=cancelled",
        "metadata": {"user_id": user["_id"], "plan": plan, "interval": interval},
        "custom_text": {"submit": {"message": "Your plan starts right away. You can cancel any time from Settings › "
                                              "Subscription."}},
    }
    if currency and currency in catalog.CURRENCIES:
        params["currency"] = currency
    if coupon:
        params["discounts"] = [{"promotion_code": _promotion_code(coupon, config)}]
    else:
        params["allow_promotion_codes"] = True
    session = stripe_api.call("POST", "/v1/checkout/sessions", params, config=config)
    return {"url": session["url"], "id": session["id"]}


def create_portal(db, user_id, *, app_url, config=None):
    doc = db[CUSTOMERS].find_one({"_id": user_id})
    if not doc or not doc.get("stripe_customer_id"):
        raise BillingError("There's no billing account yet: choose a plan first.", "NO_BILLING_ACCOUNT", 404)
    params = {"customer": doc["stripe_customer_id"], "return_url": f"{app_url}/settings/subscription"}
    portal_config = _settings(db).get("portal_configuration")
    if portal_config:
        params["configuration"] = portal_config
    session = stripe_api.call("POST", "/v1/billing_portal/sessions", params, config=config)
    return {"url": session["url"]}


def subscription_view(db, user_id):
    """What Settings › Subscription shows."""
    doc = current_subscription(db, user_id)
    has_account = db[CUSTOMERS].count_documents({"_id": user_id}, limit=1) > 0
    if not doc:
        return {"status": "none", "plan": None, "has_billing_account": has_account}
    role = db.roles.find_one({"_id": doc.get("plan")}, {"name": 1}) or {}
    return {
        "status": doc.get("status"), "plan": doc.get("plan"), "plan_name": role.get("name") or doc.get("plan"),
        "interval": doc.get("interval"), "currency": doc.get("currency"), "amount": doc.get("amount"),
        "current_period_end": doc.get("current_period_end"), "cancel_at_period_end": bool(doc.get("cancel_at_period_end")),
        "cancel_at": doc.get("cancel_at"), "trial_end": doc.get("trial_end"),
        "role_active": _role_active(db, user_id, doc.get("plan")), "has_billing_account": has_account,
        "updated_at": doc.get("updated_at"),
    }


def _role_active(db, user_id, role, now=None):
    if not role:
        return False
    live = assignments.live(db, user_id, role)
    now = now or utcnow()
    return bool(live and live.get("revoked_at") is None and (live.get("expires_at") is None or live["expires_at"] > now))


# ---------------------------------------------------------------- subscriptions → roles

def _period_end(sub, field="current_period_end"):
    if sub.get(field):
        return _ts(sub[field])
    ends = [item.get(field) for item in ((sub.get("items") or {}).get("data") or []) if item.get(field)]
    return _ts(max(ends)) if ends else None


def _paid_through(sub):
    """When the plan is paid until: the period end, or its start while the renewal invoice is still unpaid."""
    invoice = sub.get("latest_invoice")
    if isinstance(invoice, dict) and invoice.get("status") != "paid" and (invoice.get("amount_due") or 0) > 0 \
            and invoice.get("billing_reason") == "subscription_cycle":
        return _period_end(sub, "current_period_start")
    return _period_end(sub)


def _plan_of(db, sub):
    items = (sub.get("items") or {}).get("data") or []
    price = (items[0].get("price") or {}) if items else {}
    plan, interval = catalog.plan_for_lookup_key(price.get("lookup_key"))
    if plan is None and price.get("id"):
        for doc in db[CATALOG].find({"_id": {"$in": list(catalog.PLANS)}}):
            for name, entry in (doc.get("prices") or {}).items():
                if price["id"] in ([entry.get("price_id")] + list(entry.get("previous_price_ids") or [])):
                    plan, interval = doc["_id"], name
    if plan is None:
        plan = (sub.get("metadata") or {}).get("plan")
        plan = plan if plan in catalog.PLANS else None
        interval = (price.get("recurring") or {}).get("interval")
    return plan, interval, price


def _user_of(db, sub):
    customer_id = _id(sub.get("customer"))
    doc = db[CUSTOMERS].find_one({"stripe_customer_id": customer_id}) if customer_id else None
    if doc:
        return doc["_id"]
    # Our checkout puts the user id on the subscription; a subscription made in the dashboard or by a script only has
    # it on the customer (read when the customer is expanded).
    cust = sub.get("customer") if isinstance(sub.get("customer"), dict) else {}
    user_id = (sub.get("metadata") or {}).get("user_id") or (cust.get("metadata") or {}).get("user_id")
    if user_id and db.users.count_documents({"_id": user_id}, limit=1):
        if customer_id:   # a customer made outside checkout (dashboard, test clock script): remember the link
            db[CUSTOMERS].update_one({"_id": user_id}, {"$setOnInsert": {
                "stripe_customer_id": customer_id, "trial_used": False, "created_at": utcnow()}}, upsert=True)
        return user_id
    return None


def sync_subscription(db, sub, now=None):
    """Store Stripe's subscription `sub` and bring the user's plan role in line. Returns the stored doc or None."""
    now = now or utcnow()
    user_id = _user_of(db, sub)
    if not user_id:
        log.warning("billing: subscription %s belongs to no known user", sub.get("id"))
        return None
    plan, interval, price = _plan_of(db, sub)
    if not plan:
        log.warning("billing: subscription %s has no CoreSync plan price", sub.get("id"))
        return None
    doc = {
        "user_id": user_id, "customer_id": _id(sub.get("customer")), "plan": plan, "interval": interval,
        "price_id": price.get("id"), "currency": sub.get("currency") or price.get("currency"),
        "amount": price.get("unit_amount"), "status": sub.get("status"),
        "current_period_end": _period_end(sub), "cancel_at_period_end": bool(sub.get("cancel_at_period_end")),
        "cancel_at": _ts(sub.get("cancel_at")), "trial_end": _ts(sub.get("trial_end")),
        "ended_at": _ts(sub.get("ended_at")), "updated_at": now,
    }
    db[SUBSCRIPTIONS].update_one({"_id": sub["id"]}, {"$set": doc, "$setOnInsert": {"created_at": now}}, upsert=True)
    if sub.get("trial_end"):
        db[CUSTOMERS].update_one({"_id": user_id}, {"$set": {"trial_used": True}})
        claim_trial(db, (db.users.find_one({"_id": user_id}, {"email": 1}) or {}).get("email"), now)   # SF-042
    before = _effective_plan(db, user_id, now)
    apply_role(db, user_id, plan, doc["status"], _paid_through(sub), subscription_id=sub["id"], now=now)
    _notify_plan_change(db, user_id, before, now)
    return {**doc, "_id": sub["id"]}


def _effective_plan(db, user_id, now):
    """(role id, display name) of the user's plan from fresh entitlements, as the admin API computes it."""
    from rbac.me_controller import plan_of
    from rbac.service import compute
    return plan_of(db, compute(db, user_id, now=now)[0])


def _notify_plan_change(db, user_id, before, now):
    """B-101: "Your plan changed to <plan>" when billing changed the effective plan (not for a renewal)."""
    from notifications import producers
    after = _effective_plan(db, user_id, now)
    if after[0] != before[0]:
        producers.role_changed(user_id, before[1], after[1], db=db)


def _billing_assignment(db, user_id, role):
    live = assignments.live(db, user_id, role)
    return live if live and live.get("source") == "billing" else None


def apply_role(db, user_id, plan, status, period_end, *, subscription_id=None, now=None):
    """The role change for one subscription state (see the module docstring)."""
    now = now or utcnow()
    role = catalog.PLANS[plan]["role"]
    live = assignments.live(db, user_id, role)
    manual = live is not None and live.get("source") != "billing"
    if status in ENTITLED:
        expires = period_end + datetime.timedelta(days=catalog.GRACE_DAYS) if period_end else None
        if not manual and expires and expires > now:
            assignments.grant(db, user_id, role, granted_by=ACTOR, source="billing", expires_at=expires,
                              note=f"stripe {subscription_id}" if subscription_id else "", now=now)
        elif not manual and expires and _billing_assignment(db, user_id, role) \
                and not _other_entitled(db, user_id, role, subscription_id):
            # B-102: paid period + grace already over (e.g. a renewal still being collected): the role lapses
            # instead of a grant that would expire in the past; the paid invoice grants it again.
            assignments.revoke(db, user_id, role, revoked_by=ACTOR, note="renewal unpaid", now=now)
        for other in catalog.PLANS.values():       # a plan change: the old plan's billing role ends
            if other["role"] != role and _billing_assignment(db, user_id, other["role"]) \
                    and not _other_entitled(db, user_id, other["role"], subscription_id):
                assignments.revoke(db, user_id, other["role"], revoked_by=ACTOR, note="plan changed", now=now)
    elif status in ENDED:
        if _billing_assignment(db, user_id, role) and not _other_entitled(db, user_id, role, subscription_id):
            assignments.revoke(db, user_id, role, revoked_by=ACTOR, note=f"subscription {status}", now=now)
    # past_due keeps the assignment it has until its expiry (the grace period); incomplete changes nothing.


def _other_entitled(db, user_id, role, subscription_id):
    """Another of the user's subscriptions still pays for `role` (never take away what's paid for)."""
    plans = [name for name, spec in catalog.PLANS.items() if spec["role"] == role]
    return db[SUBSCRIPTIONS].count_documents({"user_id": user_id, "_id": {"$ne": subscription_id},
                                              "plan": {"$in": plans}, "status": {"$in": list(ENTITLED)}}, limit=1) > 0


# ---------------------------------------------------------------- webhook events

def record_event(db, event, now=None):
    """Store the event id first (idempotency). True when new, False for a duplicate delivery."""
    obj = (event.get("data") or {}).get("object") or {}
    now = now or utcnow()
    try:
        db[EVENTS].insert_one({"_id": event["id"], "type": event.get("type"), "object_id": obj.get("id"),
                               "livemode": bool(event.get("livemode")), "received_at": now,
                               "expires_at": now + datetime.timedelta(days=EVENT_KEEP_DAYS), "attempts": 0})
    except DuplicateKeyError:
        return False
    return True


def _subscription_id(obj, event_type):
    if event_type.startswith("customer.subscription."):
        return obj.get("id")
    if event_type == "checkout.session.completed":
        return _id(obj.get("subscription"))
    if event_type.startswith("invoice."):
        parent = ((obj.get("parent") or {}).get("subscription_details") or {}).get("subscription")
        return _id(parent or obj.get("subscription"))
    return None


def process_event(db, event_id, config=None, now=None):
    """Handle one stored event with fresh state from Stripe. Idempotent; returns "processed" | "skipped" | "done"."""
    now = now or utcnow()
    doc = db[EVENTS].find_one({"_id": event_id})
    if doc is None or doc.get("processed_at"):
        return "done"
    db[EVENTS].update_one({"_id": event_id}, {"$inc": {"attempts": 1}})
    event_type = doc.get("type") or ""
    if event_type not in HANDLED_EVENTS:
        db[EVENTS].update_one({"_id": event_id}, {"$set": {"processed_at": now}, "$unset": {"error": ""}})
        return "skipped"
    try:
        _handle(db, event_type, doc.get("object_id"), config, now)
    except Exception as exc:
        db[EVENTS].update_one({"_id": event_id}, {"$set": {"error": f"{exc.__class__.__name__}: {exc}"[:500]}})
        raise
    db[EVENTS].update_one({"_id": event_id}, {"$set": {"processed_at": now}, "$unset": {"error": ""}})
    return "processed"


def _handle(db, event_type, object_id, config, now):
    from billing import emails
    if event_type.startswith("charge."):
        _payment_reversal(db, event_type, object_id, config, now)
        return
    if event_type == "checkout.session.completed":
        obj = stripe_api.call("GET", f"/v1/checkout/sessions/{object_id}", config=config)
    elif event_type.startswith("invoice."):
        obj = stripe_api.call("GET", f"/v1/invoices/{object_id}", config=config)
    else:
        obj = {"id": object_id}
    sub_id = _subscription_id(obj, event_type)
    stored = None
    if sub_id:
        sub = stripe_api.call("GET", f"/v1/subscriptions/{sub_id}", {"expand": ["items.data.price", "customer", "latest_invoice"]},
                              config=config)
        stored = sync_subscription(db, sub, now=now)
    if not stored:
        return
    if event_type == "invoice.payment_failed":
        emails.payment_failed(db, stored, obj)
    elif event_type == "invoice.paid" and (obj.get("amount_paid") or 0) > 0:
        emails.receipt(db, stored, obj)
    elif event_type == "customer.subscription.trial_will_end":
        emails.trial_ending(db, stored)


def _payment_reversal(db, event_type, object_id, config, now):
    """SF-042: a full refund or a lost dispute ends what the charge paid for; a dispute opened is flagged."""
    if event_type == "charge.refunded":
        charge = stripe_api.call("GET", f"/v1/charges/{object_id}", config=config)
        if not charge.get("refunded"):              # partial (e.g. a proportional withdrawal): the plan goes on
            return
        reason = "charge refunded"
    else:
        dispute = stripe_api.call("GET", f"/v1/disputes/{object_id}", config=config)
        charge = stripe_api.call("GET", f"/v1/charges/{_id(dispute.get('charge'))}", config=config)
        customer = db[CUSTOMERS].find_one({"stripe_customer_id": _id(charge.get("customer"))}, {"_id": 1})
        if event_type == "charge.dispute.created":
            log.warning("billing: dispute %s opened on charge %s (user %s): answer it in the Stripe dashboard",
                        object_id, charge.get("id"), (customer or {}).get("_id"))
            if customer:
                db[CUSTOMERS].update_one({"_id": customer["_id"]}, {"$addToSet": {"disputes": object_id}})
            return
        if dispute.get("status") != "lost":
            return
        reason = "dispute lost"
    end_paid_plans(db, _id(charge.get("customer")), reason, config=config, now=now)


def end_paid_plans(db, customer_id, reason, config=None, now=None):
    """Cancel the customer's running subscriptions at Stripe now and end their billing roles. Returns the ids."""
    now = now or utcnow()
    customer = db[CUSTOMERS].find_one({"stripe_customer_id": customer_id}) if customer_id else None
    if not customer:
        log.warning("billing: %s for unknown customer %s", reason, customer_id)
        return []
    ended = []
    for doc in db[SUBSCRIPTIONS].find({"user_id": customer["_id"], "status": {"$in": list(CURRENT)}}):
        stripe_api.call("DELETE", f"/v1/subscriptions/{doc['_id']}", {"invoice_now": False, "prorate": False},
                        config=config)
        db[SUBSCRIPTIONS].update_one({"_id": doc["_id"]}, {"$set": {"status": "canceled", "ended_at": now,
                                                                     "ended_reason": reason, "updated_at": now}})
        before = _effective_plan(db, customer["_id"], now)
        apply_role(db, customer["_id"], doc["plan"], "canceled", None, subscription_id=doc["_id"], now=now)
        _notify_plan_change(db, customer["_id"], before, now)
        ended.append(doc["_id"])
    log.warning("billing: %s: ended subscriptions %s of user %s", reason, ended, customer["_id"])
    return ended


def pending_events(db, now=None, max_attempts=10, older_than_seconds=60):
    """Stored events the job never finished (lost message, Stripe down): retried by the sweep."""
    now = now or utcnow()
    cutoff = now - datetime.timedelta(seconds=older_than_seconds)
    return [doc["_id"] for doc in db[EVENTS].find(
        {"processed_at": None, "received_at": {"$lte": cutoff}, "attempts": {"$lt": max_attempts}},
        {"_id": 1}).limit(200)]


# ---------------------------------------------------------------- reconciliation and deletion

def reconcile(db, config=None, now=None):
    """E-10.10: Stripe's subscriptions are the truth. Re-sync every one, then end billing roles nothing pays for.
    Returns {"synced", "revoked", "drift": [...]}; drift is logged as a warning."""
    now = now or utcnow()
    report = {"synced": 0, "revoked": 0, "drift": [], "errors": []}
    before = {(d["user_id"], d["role"]): d.get("expires_at") for d in db.role_assignments.find(
        {"source": "billing", "active": True}, {"user_id": 1, "role": 1, "expires_at": 1})}
    seen = set()
    for sub in stripe_api.list_all("/v1/subscriptions", {"status": "all",
                                                         "expand": ["data.items.data.price", "data.customer",
                                                                    "data.latest_invoice"]},
                                   config=config):
        try:
            stored = sync_subscription(db, sub, now=now)
        except Exception as exc:          # B-102: one bad subscription must not stop the others; it stays as stored
            log.exception("billing reconciliation: subscription %s failed", sub.get("id"))
            report["errors"].append({"subscription": sub.get("id"), "error": f"{exc.__class__.__name__}: {exc}"[:300]})
            seen.add(sub.get("id"))
            continue
        if stored:
            report["synced"] += 1
            seen.add(stored["_id"])
            if stored["status"] in ENTITLED and (stored["user_id"], catalog.PLANS[stored["plan"]]["role"]) not in before:
                report["drift"].append({"user_id": stored["user_id"], "fix": "granted", "subscription": stored["_id"]})
    db[SUBSCRIPTIONS].update_many({"_id": {"$nin": list(seen)}, "status": {"$nin": list(ENDED)}},
                                  {"$set": {"status": "canceled", "updated_at": now}})
    for doc in db.role_assignments.find({"source": "billing", "active": True}):
        plans = [name for name, spec in catalog.PLANS.items() if spec["role"] == doc["role"]]
        paying = db[SUBSCRIPTIONS].count_documents({"user_id": doc["user_id"], "plan": {"$in": plans},
                                                    "status": {"$in": list(CURRENT)}}, limit=1)
        if not paying:
            assignments.revoke(db, doc["user_id"], doc["role"], revoked_by=ACTOR, note="reconciliation", now=now)
            report["revoked"] += 1
            report["drift"].append({"user_id": doc["user_id"], "fix": "revoked", "role": doc["role"]})
    if report["drift"]:
        log.warning("billing reconciliation corrected %d drift(s): %s", len(report["drift"]), report["drift"])
    return report


def cancel_for_deletion(db, user_id, config=None):
    """E-10.16: cancel the user's running subscriptions at Stripe now (no proration refund; invoices stay in Stripe
    as tax records), then delete or minimise the Stripe customer (SF-041, `forget_customer`). Raises StripeError if
    Stripe can't be reached, so the deletion stops instead of leaving a charge or the customer behind.
    Returns the ids cancelled."""
    customer = db[CUSTOMERS].find_one({"_id": user_id})
    if not customer:
        return []
    if not stripe_api.configured(config):
        if db[SUBSCRIPTIONS].count_documents({"user_id": user_id, "status": {"$in": list(CURRENT)}}, limit=1):
            raise stripe_api.StripeError("Stripe isn't configured; the subscription can't be cancelled.",
                                         code="not_configured")
        return []
    cancelled = []
    for sub in stripe_api.list_all("/v1/subscriptions", {"customer": customer["stripe_customer_id"], "status": "all"},
                                   config=config):
        if sub.get("status") in ENDED:
            continue
        stripe_api.call("DELETE", f"/v1/subscriptions/{sub['id']}", {"invoice_now": False, "prorate": False},
                        config=config)
        cancelled.append(sub["id"])
    forget_customer(customer["stripe_customer_id"], config=config)
    return cancelled


# SF-041: what's left of an erased user's Stripe customer that has invoices (they are the tax record and keep their own
# copy of the buyer's name, address and tax ids): nothing that identifies the person or links back to our user id.
MINIMISED_CUSTOMER = {"email": "", "name": "", "phone": "", "description": "", "address": "", "shipping": "",
                      "preferred_locales": "", "metadata": {"user_id": ""}}


def forget_customer(customer_id, config=None):
    """SF-041 (GDPR Art. 17): delete the Stripe customer when no invoice was ever finalised (someone who opened
    Checkout and never paid); otherwise keep it for the invoices (tax law: docs/privacy/retention.md) with its own
    contact details and our user id removed. Returns "deleted" | "minimised"."""
    finalised = any(invoice.get("status") != "draft" for invoice in
                    stripe_api.list_all("/v1/invoices", {"customer": customer_id}, config=config))
    if not finalised:
        try:
            stripe_api.call("DELETE", f"/v1/customers/{customer_id}", config=config)
        except stripe_api.StripeError as exc:
            if exc.status != 404:          # already gone (deleted in the dashboard): nothing to do
                raise
        return "deleted"
    stripe_api.call("POST", f"/v1/customers/{customer_id}", MINIMISED_CUSTOMER, config=config)
    return "minimised"
