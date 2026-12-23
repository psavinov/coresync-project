"""Billing (plan 10): Stripe client, plans, Checkout / Portal sessions, webhook signature and idempotency, subscription
→ role mapping (E-10.09), reconciliation (E-10.10), emails (E-10.15) and account deletion (E-10.16). Stripe is faked."""
import datetime as dt
import json

import pytest
from conftest import APP, insert_user

from billing import catalog, service, stripe_api
from rbac import assignments

WHSEC = "whsec_test_secret"
NOW = dt.datetime(2026, 12, 14, 12, 0)
PERIOD_END = int(dt.datetime(2027, 1, 14, 12, 0, tzinfo=dt.timezone.utc).timestamp())
PRICES = {(plan, interval): f"price_{plan}_{interval}" for plan in catalog.PLANS for interval in catalog.INTERVALS}


class FakeStripe:
    """Records calls and answers from `objects` (path → object) or the handler for a path prefix."""

    def __init__(self):
        self.calls, self.objects, self.subscriptions, self.invoices = [], {}, [], []
        self.fail, self.deleted_customers, self.next_customer = None, set(), "cus_1"

    def __call__(self, method, path, params=None, *, idempotency_key=None, config=None, session=None):
        self.calls.append((method, path, params or {}))
        if self.fail:
            raise stripe_api.StripeError(self.fail, status=500)
        if method == "POST" and path == "/v1/customers":
            return {"id": self.next_customer}
        if method == "GET" and path.startswith("/v1/customers/") and path.count("/") == 3:
            customer_id = path.rsplit("/", 1)[1]
            if customer_id in self.deleted_customers:
                raise stripe_api.StripeError(f"No such customer: '{customer_id}'", status=404, code="resource_missing")
            return {"id": customer_id}
        if method == "POST" and path == "/v1/checkout/sessions":
            return {"id": "cs_1", "url": "https://checkout.stripe.com/c/pay/cs_1"}
        if method == "POST" and path == "/v1/billing_portal/sessions":
            return {"url": "https://billing.stripe.com/p/session/1"}
        if method == "GET" and path == "/v1/promotion_codes":
            return {"data": [{"id": "promo_1"}] if params.get("code") == "STUDENT" else []}
        if method == "GET" and path == "/v1/subscriptions":
            return {"data": list(self.subscriptions), "has_more": False}
        if method == "DELETE" and path.startswith("/v1/subscriptions/"):
            return {"id": path.rsplit("/", 1)[1], "status": "canceled"}
        if method == "GET" and path == "/v1/invoices":
            return {"data": [i for i in self.invoices if i["customer"] == params.get("customer")], "has_more": False}
        if method == "DELETE" and path.startswith("/v1/customers/"):
            self.deleted_customers.add(path.rsplit("/", 1)[1])
            return {"id": path.rsplit("/", 1)[1], "deleted": True}
        if method == "POST" and path.startswith("/v1/customers/"):
            return {"id": path.rsplit("/", 1)[1]}
        if path in self.objects:
            return self.objects[path]
        raise stripe_api.StripeError(f"no fake for {method} {path}", status=404)

    def posted(self, path):
        return [params for method, p, params in self.calls if method == "POST" and p == path]


@pytest.fixture
def stripe(monkeypatch, db):
    fake = FakeStripe()
    monkeypatch.setattr(stripe_api, "call", fake)
    monkeypatch.setitem(APP.config, "stripe_secret_key", "sk_test_fake")
    monkeypatch.setitem(APP.config, "stripe_webhook_secret", WHSEC)
    monkeypatch.setitem(APP.config, "billing_enabled", True)
    for plan, spec in catalog.PLANS.items():
        db[service.CATALOG].insert_one({
            "_id": plan, "role": spec["role"], "trial_days": spec["trial_days"], "active": True,
            "stripe_product_id": f"coresync_{plan}",
            "prices": {i: {"price_id": PRICES[(plan, i)], "lookup_key": catalog.lookup_key(plan, i),
                           "amounts": spec["prices"][i]} for i in catalog.INTERVALS}})
    db[service.SETTINGS].insert_one({"_id": service.SETTINGS_ID, "tax": {"provider": "stripe_tax", "vat_scheme": "small_seller"},
                                     "portal_configuration": "bpc_1"})
    return fake


def subscription(status="active", plan="premium", interval="month", sub_id="sub_1", customer="cus_1", **extra):
    price = {"id": PRICES[(plan, interval)], "lookup_key": catalog.lookup_key(plan, interval), "currency": "eur",
             "unit_amount": catalog.PLANS[plan]["prices"][interval]["eur"], "recurring": {"interval": interval}}
    return {"id": sub_id, "object": "subscription", "customer": customer, "status": status, "currency": "eur",
            "cancel_at_period_end": False, "metadata": {"user_id": "u1", "plan": plan},
            "items": {"data": [{"price": price, "current_period_end": PERIOD_END}]}, **extra}


def customer(db, user_id="u1", stripe_id="cus_1"):
    db[service.CUSTOMERS].insert_one({"_id": user_id, "stripe_customer_id": stripe_id, "trial_used": False})


def event(event_type, object_id, event_id="evt_1"):
    return {"id": event_id, "object": "event", "type": event_type, "livemode": False,
            "data": {"object": {"id": object_id, "object": "x"}}}


def send(client, payload, secret=WHSEC, signature=None):
    body = json.dumps(payload)
    return client.post("/billing/webhook", data=body, content_type="application/json",
                       headers={"Stripe-Signature": signature or stripe_api.sign(body, secret)})


def text_of(mail):
    return mail.get_body(("plain",)).get_content()


def role_of(db, user_id="u1", role="premium"):
    return assignments.live(db, user_id, role)


# ---------------------------------------------------------------- client


def test_form_encoding_nests_dicts_lists_and_booleans():
    assert stripe_api.encode({"a": {"b": 1, "c": None}, "items": [{"price": "p"}], "x": True, "keys": ["k"]}) == [
        ("a[b]", "1"), ("items[0][price]", "p"), ("x", "true"), ("keys[0]", "k")]


def test_signature_verification():
    body = b'{"id":"evt_1"}'
    stripe_api.verify_signature(body, stripe_api.sign(body, WHSEC), WHSEC)
    for header in (None, "t=1", stripe_api.sign(body, "whsec_other"), stripe_api.sign(body, WHSEC, timestamp=1)):
        with pytest.raises(stripe_api.SignatureError):
            stripe_api.verify_signature(body, header, WHSEC)
    with pytest.raises(stripe_api.SignatureError):
        stripe_api.verify_signature(body + b" ", stripe_api.sign(body, WHSEC), WHSEC)


def test_lookup_keys_round_trip():
    assert catalog.plan_for_lookup_key("coresync_premium_year") == ("premium", "year")
    assert catalog.plan_for_lookup_key("other") == (None, None)
    assert catalog.plan_for_lookup_key("coresync_advanced_month") == ("premium", "month")          # retired (I-07.15)


# ---------------------------------------------------------------- plans


def test_plans_list_prices_features_and_free(client, stripe):
    body = client.get("/billing/plans").get_json()
    assert body["enabled"] is True and body["available"] is True and body["primary_currency"] == "eur" and body["vat_included"] is True
    assert [p["id"] for p in body["plans"]] == ["premium"]
    premium = body["plans"][0]
    assert premium["prices"]["year"]["amounts"] == {"eur": 7999, "usd": 7999}
    assert premium["trial_days"] == 14 and premium["features"]["suggestions.ai"] == {"enabled": True}
    assert "price_id" not in json.dumps(body)
    assert body["free"]["id"] == "free" and body["free"]["features"]["values.max"] == {"limit": 10}


def test_plans_unavailable_without_stripe(client, db):
    assert client.get("/billing/plans").get_json()["available"] is False


def test_plans_listed_before_the_stripe_sync(client, db, monkeypatch):
    """Beta: no catalogue in Stripe yet; the plans page still shows the prices from catalog.py (not available)."""
    monkeypatch.setitem(APP.config, "billing_enabled", True)
    monkeypatch.setitem(APP.config, "stripe_secret_key", "sk_test_fake")
    body = client.get("/billing/plans").get_json()
    assert body["available"] is False
    assert [(p["id"], p["prices"]["month"]["amounts"]["eur"]) for p in body["plans"]] == [("premium", 799)]
    assert body["plans"][0]["trial_days"] == 14 and body["plans"][0]["features"]["reports.compare"] == {"enabled": True}


# ---------------------------------------------------------------- checkout and portal


def checkout(client, headers, **body):
    return client.post("/billing/checkout-session", headers=headers,
                       json={"plan": "premium", "interval": "month", "immediate_start": True, **body})


def test_checkout_creates_customer_and_session(client, stripe, headers, db):
    response = checkout(client, headers, currency="usd")
    assert response.status_code == 200 and response.get_json()["url"].startswith("https://checkout.stripe.com/")
    assert stripe.posted("/v1/customers")[0]["metadata"] == {"user_id": "u1"}
    assert db[service.CUSTOMERS].find_one({"_id": "u1"})["stripe_customer_id"] == "cus_1"
    params = stripe.posted("/v1/checkout/sessions")[0]
    assert params["mode"] == "subscription" and params["customer"] == "cus_1" and params["client_reference_id"] == "u1"
    assert params["line_items"] == [{"price": "price_premium_month", "quantity": 1}]
    assert params["automatic_tax"] == {"enabled": True}       # E-10.03: Stripe Tax from the billing address
    assert params["managed_payments"] == {"enabled": False}   # B-099: we're the seller, not Stripe
    assert params["subscription_data"]["trial_period_days"] == 14
    assert params["subscription_data"]["metadata"]["user_id"] == "u1"
    assert params["subscription_data"]["metadata"]["withdrawal_refund"] == "proportional"     # asked to start now
    assert params["subscription_data"]["metadata"]["immediate_start_requested_at"].endswith("Z")
    assert params["billing_address_collection"] == "required" and params["currency"] == "usd"
    assert params["allow_promotion_codes"] is True
    assert "/billing/success?session_id={CHECKOUT_SESSION_ID}" in params["success_url"]
    checkout(client, headers)
    assert len(stripe.posted("/v1/customers")) == 1          # the customer is reused


def test_checkout_no_second_trial_and_coupon(client, stripe, headers, db):
    customer(db)
    db[service.CUSTOMERS].update_one({"_id": "u1"}, {"$set": {"trial_used": True}})
    assert checkout(client, headers, coupon="STUDENT").status_code == 200
    params = stripe.posted("/v1/checkout/sessions")[0]
    assert "trial_period_days" not in params["subscription_data"]
    assert params["discounts"] == [{"promotion_code": "promo_1"}] and "allow_promotion_codes" not in params
    response = checkout(client, headers, coupon="NOPE")
    assert response.status_code == 400 and response.get_json()["code"] == "COUPON_INVALID"


def test_checkout_rules(client, stripe, headers, db):
    # B-097: starting right away is optional; it only decides what a withdrawal within 14 days costs.
    response = checkout(client, headers, immediate_start=False)
    assert response.status_code == 200
    metadata = stripe.posted("/v1/checkout/sessions")[-1]["subscription_data"]["metadata"]
    assert metadata["withdrawal_refund"] == "full" and "immediate_start_requested_at" not in metadata
    assert checkout(client, headers, plan="admin").status_code == 400
    service.sync_subscription(db, subscription(), now=NOW)
    response = checkout(client, headers)
    assert response.status_code == 409 and response.get_json()["code"] == "ALREADY_SUBSCRIBED"
    assert client.post("/billing/checkout-session", json={}).status_code == 401


def test_billing_disabled_lists_prices_but_sells_nothing(client, stripe, headers, db, monkeypatch):
    """Beta: BILLING_ENABLED off. Prices still listed (not available), checkout and portal refused, Stripe untouched;
    subscriptions and webhooks keep working so an existing subscription still ends correctly."""
    monkeypatch.setitem(APP.config, "billing_enabled", False)
    body = client.get("/billing/plans").get_json()
    assert body["enabled"] is False and body["available"] is False and len(body["plans"]) == 1
    customer(db)
    for response in (checkout(client, headers), client.post("/billing/portal-session", headers=headers)):
        assert response.status_code == 503 and response.get_json()["code"] == "BILLING_DISABLED"
    assert checkout(client, headers, plan="gold").get_json()["code"] == "BILLING_DISABLED"   # flag first
    assert stripe.calls == []
    assert client.get("/users/u1/subscription", headers=headers).status_code == 200


def test_billing_is_off_by_default():
    from config import load_config
    assert load_config({"DEV_MODE": "true"})["billing_enabled"] is False
    assert load_config({"DEV_MODE": "true", "BILLING_ENABLED": "true"})["billing_enabled"] is True


def test_checkout_unavailable(client, db, headers, monkeypatch):
    monkeypatch.setitem(APP.config, "billing_enabled", True)
    monkeypatch.setitem(APP.config, "stripe_secret_key", None)
    response = checkout(client, headers)
    assert response.status_code == 503 and response.get_json()["code"] == "BILLING_UNAVAILABLE"


def test_stripe_outage_answers_503(client, stripe, headers):
    stripe.fail = "boom"
    assert checkout(client, headers).get_json()["code"] == "BILLING_UNAVAILABLE"


def test_portal_session(client, stripe, headers, db):
    response = client.post("/billing/portal-session", headers=headers)
    assert response.status_code == 404 and response.get_json()["code"] == "NO_BILLING_ACCOUNT"
    customer(db)
    response = client.post("/billing/portal-session", headers=headers)
    assert response.get_json() == {"url": "https://billing.stripe.com/p/session/1"}
    params = stripe.posted("/v1/billing_portal/sessions")[0]
    assert params["customer"] == "cus_1" and params["configuration"] == "bpc_1"
    assert params["return_url"].endswith("/settings/subscription")


# ---------------------------------------------------------------- webhook


def test_webhook_rejects_bad_signature(client, stripe, db):
    response = send(client, event("customer.subscription.updated", "sub_1"), secret="whsec_wrong")
    assert response.status_code == 400 and response.get_json()["code"] == "INVALID_SIGNATURE"
    assert send(client, {"no": "id"}).status_code == 400
    assert db[service.EVENTS].count_documents({}) == 0


def test_webhook_grants_role_and_ignores_duplicates(client, stripe, db, user):
    customer(db)
    stripe.objects["/v1/subscriptions/sub_1"] = subscription()
    response = send(client, event("customer.subscription.created", "sub_1"))
    assert response.status_code == 200 and response.get_json() == {"received": True}
    grant = role_of(db)
    assert grant["source"] == "billing" and grant["expires_at"] == dt.datetime(2027, 1, 17, 12, 0)
    assert db[service.EVENTS].find_one({"_id": "evt_1"})["processed_at"] is not None
    calls = len(stripe.calls)
    assert send(client, event("customer.subscription.created", "sub_1")).get_json()["duplicate"] is True
    assert len(stripe.calls) == calls                        # a redelivery does nothing


def test_checkout_completed_and_invoice_events_read_the_subscription(client, stripe, db, user):
    customer(db)
    stripe.objects["/v1/subscriptions/sub_1"] = subscription()
    stripe.objects["/v1/checkout/sessions/cs_1"] = {"id": "cs_1", "subscription": "sub_1"}
    stripe.objects["/v1/invoices/in_1"] = {"id": "in_1", "amount_paid": 0,
                                           "parent": {"subscription_details": {"subscription": "sub_1"}}}
    send(client, event("checkout.session.completed", "cs_1"))
    assert role_of(db)
    send(client, event("invoice.paid", "in_1", event_id="evt_2"))
    assert db[service.EVENTS].count_documents({"processed_at": {"$ne": None}}) == 2


def test_unhandled_event_is_recorded_and_skipped(client, stripe, db):
    send(client, event("customer.created", "cus_9"))
    assert db[service.EVENTS].find_one({"_id": "evt_1"})["processed_at"] is not None
    assert stripe.calls == []


def test_failed_processing_is_kept_for_the_sweep(client, stripe, db, user):
    customer(db)
    stripe.fail = "down"
    assert send(client, event("customer.subscription.updated", "sub_1")).status_code == 200
    doc = db[service.EVENTS].find_one({"_id": "evt_1"})
    assert doc.get("processed_at") is None and "down" in doc["error"]
    stripe.fail = None
    stripe.objects["/v1/subscriptions/sub_1"] = subscription()
    assert service.pending_events(db, now=dt.datetime.utcnow() + dt.timedelta(minutes=5)) == ["evt_1"]
    assert service.process_event(db, "evt_1") == "processed" and role_of(db)


# ---------------------------------------------------------------- subscription → role (E-10.09)


@pytest.mark.parametrize("status,granted", [("active", True), ("trialing", True), ("incomplete", False),
                                            ("past_due", False), ("canceled", False)])
def test_status_on_first_sight(stripe, db, user, status, granted):
    customer(db)
    service.sync_subscription(db, subscription(status=status), now=NOW)
    assert bool(role_of(db)) is granted


def test_lifecycle_past_due_keeps_then_canceled_ends(stripe, db, user):
    customer(db)
    service.sync_subscription(db, subscription(), now=NOW)
    expires = role_of(db)["expires_at"]
    later = PERIOD_END + 30 * 86400
    past_due = subscription(status="past_due")
    past_due["items"]["data"][0]["current_period_end"] = later
    service.sync_subscription(db, past_due, now=NOW)
    assert role_of(db)["expires_at"] == expires              # grace: no free month for an unpaid renewal
    service.sync_subscription(db, subscription(status="canceled"), now=NOW)
    assert role_of(db) is None
    assert db.role_assignments.find_one({"user_id": "u1"})["revoked_by"] == service.ACTOR


def test_unpaid_ends_and_renewal_extends(stripe, db, user):
    customer(db)
    service.sync_subscription(db, subscription(), now=NOW)
    renewed = subscription()
    renewed["items"]["data"][0]["current_period_end"] = PERIOD_END + 31 * 86400
    service.sync_subscription(db, renewed, now=NOW)
    assert role_of(db)["expires_at"] == dt.datetime(2027, 2, 17, 12, 0)
    service.sync_subscription(db, subscription(status="unpaid"), now=NOW)
    assert role_of(db) is None


def test_a_change_of_interval_keeps_the_role(stripe, db, user):
    customer(db)
    service.sync_subscription(db, subscription(), now=NOW)
    service.sync_subscription(db, subscription(plan="premium", interval="year"), now=NOW)
    assert role_of(db, role="premium")
    assert db[service.SUBSCRIPTIONS].find_one({"_id": "sub_1"})["interval"] == "year"


def test_a_subscription_on_the_retired_plan_keeps_its_price_and_gives_premium(client, stripe, headers, db, user):
    """I-07.15: found by its lookup key, by the catalogue's old price id, or by the checkout's metadata."""
    customer(db)
    db[service.CATALOG].insert_one({"_id": "advanced", "active": False, "prices": {"month": {"price_id": "price_adv"}}})
    old = subscription()
    price = old["items"]["data"][0]["price"]
    price.update(id="price_adv", lookup_key="coresync_advanced_month", unit_amount=299)
    for change in ({}, {"lookup_key": None}, {"id": "price_unknown"}):
        price.update(change)
        old["metadata"]["plan"] = "advanced"
        stored = service.sync_subscription(db, old, now=NOW)
        assert stored["plan"] == "premium" and stored["amount"] == 299 and role_of(db)
    assert client.get("/billing/plans").get_json()["available"] is True                            # the retired one doesn't count
    assert checkout(client, headers, plan="advanced").status_code == 400


def test_the_sync_takes_the_retired_plan_off_sale(stripe, db):
    from scripts.stripe_sync import Sync
    stripe.objects["/v1/products/coresync_advanced"] = {"id": "coresync_advanced", "active": True}
    stripe.objects["/v1/prices"] = {"data": [{"id": "price_a", "lookup_key": "coresync_advanced_month"}], "has_more": False}
    stripe.objects["/v1/prices/price_a"] = {"id": "price_a"}
    lines = []
    Sync(APP.config, db, out=lines.append).retire("advanced")
    assert stripe.posted("/v1/prices/price_a") == stripe.posted("/v1/products/coresync_advanced") == [{"active": False}]
    del stripe.objects["/v1/products/coresync_advanced"]
    Sync(APP.config, db, out=lines.append).retire("advanced")                                      # never synced: nothing to do
    assert len(lines) == 2


def test_manual_grant_is_never_touched(stripe, db, user):
    customer(db)
    assignments.grant(db, "u1", "premium", granted_by="admin", source="manual")
    service.sync_subscription(db, subscription(), now=NOW)
    service.sync_subscription(db, subscription(status="canceled"), now=NOW)
    grant = role_of(db)
    assert grant["source"] == "manual" and grant.get("expires_at") is None


def test_unknown_customer_or_price_changes_nothing(stripe, db, user):
    assert service.sync_subscription(db, subscription(customer="cus_x", metadata={}), now=NOW) is None
    customer(db)
    odd = subscription()
    odd["items"]["data"][0]["price"] = {"id": "price_other", "lookup_key": None}
    odd["metadata"] = {"user_id": "u1"}
    assert service.sync_subscription(db, odd, now=NOW) is None
    assert db.role_assignments.count_documents({}) == 0


def test_billing_never_grants_staff_roles(db, user):
    with pytest.raises(assignments.NotAllowed):
        assignments.grant(db, "u1", "admin", granted_by=service.ACTOR, source="billing")


def test_subscription_view(client, stripe, db, headers):
    assert client.get("/users/u1/subscription", headers=headers).get_json() == {
        "status": "none", "plan": None, "has_billing_account": False}
    customer(db)
    with APP.app_context():
        service.sync_subscription(db, subscription(status="trialing", trial_end=PERIOD_END, cancel_at_period_end=True),
                                  now=NOW)
    body = client.get("/users/u1/subscription", headers=headers).get_json()
    assert body["status"] == "trialing" and body["plan"] == "premium" and body["plan_name"] == "Premium"
    assert body["cancel_at_period_end"] is True and body["role_active"] is True and body["amount"] == 799
    assert body["current_period_end"].startswith("2027-01-14")
    assert client.get("/users/u2/subscription", headers=headers).status_code == 403


# ---------------------------------------------------------------- reconciliation (E-10.10)


def test_reconcile_corrects_injected_drift(stripe, db, user):
    insert_user(db, user_id="u2", email="two@example.com")
    customer(db)
    customer(db, "u2", "cus_2")
    stripe.subscriptions = [subscription()]                   # u1 pays, but its role was lost (missed webhook)
    assignments.grant(db, "u2", "premium", granted_by=service.ACTOR, source="billing",
                      expires_at=dt.datetime(2030, 1, 1))     # u2 holds a paid role nothing pays for
    report = service.reconcile(db, now=NOW)
    assert report["synced"] == 1 and report["revoked"] == 1
    assert role_of(db) and role_of(db, "u2", "premium") is None
    assert {d["fix"] for d in report["drift"]} == {"granted", "revoked"}
    assert service.reconcile(db, now=NOW)["drift"] == []    # nothing left to fix


# ---------------------------------------------------------------- emails (E-10.15)


def test_failed_payment_sends_dunning_email(client, stripe, db, user, outbox):
    customer(db)
    db.users.update_one({"_id": "u1"}, {"$set": {"language": "es"}})
    stripe.objects["/v1/subscriptions/sub_1"] = subscription(status="past_due")
    stripe.objects["/v1/invoices/in_1"] = {"id": "in_1", "amount_due": 799, "currency": "eur",
                                           "next_payment_attempt": PERIOD_END,
                                           "parent": {"subscription_details": {"subscription": "sub_1"}}}
    send(client, event("invoice.payment_failed", "in_1"))
    mail = outbox[-1]
    assert mail["To"] == "user@example.com" and "7,99\u00a0€" in text_of(mail) and "Premium" in text_of(mail)


def test_receipt_and_trial_emails(client, stripe, db, user, outbox):
    customer(db)
    stripe.objects["/v1/subscriptions/sub_1"] = subscription(status="trialing", trial_end=PERIOD_END)
    stripe.objects["/v1/invoices/in_1"] = {"id": "in_1", "amount_paid": 799, "currency": "eur",
                                           "hosted_invoice_url": "https://invoice.stripe.com/i/1",
                                           "parent": {"subscription_details": {"subscription": "sub_1"}}}
    send(client, event("invoice.paid", "in_1"))
    assert "€7.99" in text_of(outbox[-1]) and "https://invoice.stripe.com/i/1" in text_of(outbox[-1])
    send(client, event("customer.subscription.trial_will_end", "sub_1", event_id="evt_2"))
    assert "14 Jan 2027" in text_of(outbox[-1])


def test_money_format():
    from billing.emails import money
    assert money(299, "eur", "en") == "€2.99" and money(7999, "usd", "ru") == "79,99 $"


# ---------------------------------------------------------------- account deletion (E-10.16)


def test_deletion_cancels_the_subscription(client, stripe, db, headers):
    customer(db)
    stripe.subscriptions = [subscription(), subscription(sub_id="sub_old", status="canceled")]
    response = client.delete("/users/u1", headers=headers, json={"password": "secret123"})
    assert response.status_code == 200
    deletes = [path for method, path, _ in stripe.calls if method == "DELETE"]
    assert "/v1/subscriptions/sub_1" in deletes and "/v1/subscriptions/sub_old" not in deletes
    assert db[service.CUSTOMERS].count_documents({}) == 0 and db.users.count_documents({"_id": "u1"}) == 0


def test_deletion_stops_when_stripe_is_down(client, stripe, db, headers):
    customer(db)
    stripe.fail = "down"
    response = client.delete("/users/u1", headers=headers, json={"password": "secret123"})
    assert response.status_code == 503 and response.get_json()["code"] == "BILLING_UNAVAILABLE"
    assert db.users.count_documents({"_id": "u1"}) == 1


def test_deletion_without_billing_never_calls_stripe(client, stripe, headers):
    assert client.delete("/users/u1", headers=headers, json={"password": "secret123"}).status_code == 200
    assert stripe.calls == []


# ---------------------------------------------------------------- config


def test_config_rules():
    from config import ConfigError, load_config
    base = {"SECRET_KEY": "x" * 40, "DEV_MODE": "true", "CORESYNC_ENV_FILE": "/nonexistent"}
    assert load_config({**base, "STRIPE_SECRET_KEY": "sk_test_1"})["stripe_secret_key"] == "sk_test_1"
    for bad in ({"STRIPE_SECRET_KEY": "pk_test_1"}, {"STRIPE_SECRET_KEY": "sk_live_1"}):
        with pytest.raises(ConfigError):
            load_config({**base, **bad})


def test_auth_required_for_user_endpoints(client, db):
    for method, path in (("post", "/billing/portal-session"), ("get", "/users/u1/subscription")):
        assert getattr(client, method)(path).status_code == 401


def test_dashboard_subscription_found_through_customer_metadata(stripe, db, user):
    """A subscription made outside our checkout carries the user id only on the (expanded) customer."""
    sub = subscription(customer={"id": "cus_9", "metadata": {"user_id": "u1"}}, metadata={})
    assert service.sync_subscription(db, sub, now=NOW)["user_id"] == "u1"
    assert role_of(db) and db[service.CUSTOMERS].find_one({"_id": "u1"})["stripe_customer_id"] == "cus_9"


def test_renewal_extends_the_role_only_once_the_invoice_is_paid(stripe, db, user):
    """Found on a test clock: Stripe moves the period on before charging; an unpaid renewal isn't a paid month."""
    next_end = int(dt.datetime(2027, 2, 14, 12, 0, tzinfo=dt.timezone.utc).timestamp())
    service.sync_subscription(db, subscription(), now=NOW)
    paid_until = role_of(db)["expires_at"]
    renewal = {"status": "open", "amount_due": 799, "billing_reason": "subscription_cycle"}
    rolled = subscription(latest_invoice=renewal)
    rolled["items"]["data"][0].update(current_period_start=PERIOD_END, current_period_end=next_end)
    service.sync_subscription(db, rolled, now=NOW)
    assert role_of(db)["expires_at"] == paid_until
    service.sync_subscription(db, {**rolled, "status": "past_due"}, now=NOW)
    assert role_of(db)["expires_at"] == paid_until
    service.sync_subscription(db, {**rolled, "latest_invoice": {**renewal, "status": "paid"}}, now=NOW)
    assert role_of(db)["expires_at"] == dt.datetime(2027, 2, 17, 12, 0)


def test_webhook_secret_from_the_stripe_listen_file(tmp_path):
    """Local compose: stripe-listen writes its signing secret to a shared file; the variable still wins."""
    path = tmp_path / "webhook_secret"
    assert stripe_api.webhook_secret({"stripe_webhook_secret_file": str(path)}) is None
    path.write_text("whsec_from_file\n")
    assert stripe_api.webhook_secret({"stripe_webhook_secret_file": str(path)}) == "whsec_from_file"
    assert stripe_api.webhook_secret({"stripe_webhook_secret": "whsec_env",
                                      "stripe_webhook_secret_file": str(path)}) == "whsec_env"


def test_compose_stripe_listen_forwards_every_handled_event():
    import pathlib
    import re
    compose = (pathlib.Path(__file__).resolve().parents[2] / "docker-compose.yml").read_text()
    events = re.search(r"--events ([a-z_.,]+)", compose).group(1).split(",")
    assert sorted(events) == sorted(service.HANDLED_EVENTS)
    assert "--forward-to http://api:8000/api/v1/billing/webhook" in compose


def test_checkout_replaces_a_customer_deleted_in_stripe(client, stripe, headers, db):
    """B-099: the stored Stripe customer was deleted (dashboard, test clock): checkout makes a new one, trial kept."""
    customer(db)
    db[service.CUSTOMERS].update_one({"_id": "u1"}, {"$set": {"trial_used": True}})
    stripe.deleted_customers.add("cus_1")
    stripe.next_customer = "cus_2"
    assert checkout(client, headers).status_code == 200
    assert stripe.posted("/v1/checkout/sessions")[-1]["customer"] == "cus_2"
    doc = db[service.CUSTOMERS].find_one({"_id": "u1"})
    assert doc["stripe_customer_id"] == "cus_2" and doc["replaced_customer_ids"] == ["cus_1"] and doc["trial_used"]
    assert "trial_period_days" not in stripe.posted("/v1/checkout/sessions")[-1]["subscription_data"]


def test_billing_plan_changes_notify_the_user_but_renewals_dont(app, stripe, db, user, bus):
    """B-101: start and end each say "Your plan changed"; a renewal or another interval (same plan) says nothing."""
    def notices():
        return [n["i18n"]["params"] for n in db.notifications.find({"user_id": "u1"}).sort("_id", 1)
                if n["i18n"]["code"] == "ROLE_CHANGED"]
    with app.app_context():
        customer(db)
        service.sync_subscription(db, subscription(), now=NOW)
        renewed = subscription()
        renewed["items"]["data"][0]["current_period_end"] = PERIOD_END + 31 * 86400
        service.sync_subscription(db, renewed, now=NOW)
        service.sync_subscription(db, subscription(interval="year"), now=NOW)
        service.sync_subscription(db, subscription(plan="premium", status="canceled"), now=NOW)
    assert notices() == [{"old": "Free", "new": "Premium"}, {"old": "Premium", "new": "Free"}]


def test_unpaid_renewal_past_the_grace_lapses_without_error(stripe, db, user):
    """B-102: active, renewal invoice still open, period started > GRACE_DAYS ago: no grant in the past, role ends."""
    customer(db)
    service.sync_subscription(db, subscription(), now=NOW)
    started = int((NOW - dt.timedelta(days=5)).replace(tzinfo=dt.timezone.utc).timestamp())
    rolled = subscription(latest_invoice={"status": "open", "amount_due": 799, "billing_reason": "subscription_cycle"})
    rolled["items"]["data"][0].update(current_period_start=started, current_period_end=PERIOD_END)
    assert service.sync_subscription(db, rolled, now=NOW)["status"] == "active"
    assert role_of(db) is None
    service.sync_subscription(db, {**rolled, "latest_invoice": {"status": "paid"}}, now=NOW)
    assert role_of(db)["expires_at"] == dt.datetime(2027, 1, 17, 12, 0)


def test_reconcile_continues_past_a_failing_subscription(stripe, db, user, monkeypatch):
    """B-102: one subscription that can't be synced is reported; the others are still synced, none is cancelled."""
    customer(db)
    stripe.subscriptions = [subscription(sub_id="sub_bad"), subscription(sub_id="sub_1")]
    real = service.sync_subscription

    def flaky(db_, sub, now=None):
        if sub["id"] == "sub_bad":
            raise RuntimeError("boom")
        return real(db_, sub, now=now)
    monkeypatch.setattr(service, "sync_subscription", flaky)
    report = service.reconcile(db, now=NOW)
    assert report["synced"] == 1 and report["errors"] == [{"subscription": "sub_bad", "error": "RuntimeError: boom"}]
    assert role_of(db)


# ---------------------------------------------------------------- SF-042: one trial per address, payment reversals

def test_a_deleted_and_recreated_account_gets_no_second_trial(client, stripe, headers, db):
    customer(db)
    stripe.objects["/v1/subscriptions/sub_1"] = subscription(status="trialing", trial_end=PERIOD_END)
    send(client, event("customer.subscription.created", "sub_1"))
    assert db[service.TRIAL_CLAIMS].count_documents({}) == 1
    claim = db[service.TRIAL_CLAIMS].find_one()
    assert "user@example.com" not in str(claim) and "u1" not in str(claim)      # a keyed hash, nothing else

    stripe.subscriptions = [subscription(status="trialing")]
    assert client.delete("/users/u1", headers=headers, json={"password": "secret123"}).status_code == 200
    assert db[service.CUSTOMERS].count_documents({}) == 0 and db[service.TRIAL_CLAIMS].count_documents({}) == 1

    insert_user(db, user_id="u9", email="User@Example.com")                  # same address, new account
    stripe.next_customer = "cus_9"
    from conftest import auth
    assert checkout(client, auth("u9")).status_code == 200
    assert "trial_period_days" not in stripe.posted("/v1/checkout/sessions")[-1]["subscription_data"]

    insert_user(db, user_id="u8", email="fresh@example.com")
    stripe.next_customer = "cus_8"
    assert checkout(client, auth("u8")).status_code == 200
    assert stripe.posted("/v1/checkout/sessions")[-1]["subscription_data"]["trial_period_days"] == 14


def _paying(client, stripe, db):
    customer(db)
    stripe.objects["/v1/subscriptions/sub_1"] = subscription()
    send(client, event("customer.subscription.created", "sub_1", event_id="evt_sub"))
    assert role_of(db)


def test_a_full_refund_ends_the_plan_and_a_partial_one_does_not(client, stripe, db, user):
    _paying(client, stripe, db)
    stripe.objects["/v1/charges/ch_part"] = {"id": "ch_part", "customer": "cus_1", "refunded": False,
                                             "amount_refunded": 100}
    send(client, event("charge.refunded", "ch_part", event_id="evt_part"))
    assert role_of(db) and not [c for c in stripe.calls if c[0] == "DELETE"]

    stripe.objects["/v1/charges/ch_full"] = {"id": "ch_full", "customer": "cus_1", "refunded": True}
    send(client, event("charge.refunded", "ch_full", event_id="evt_full"))
    assert ("DELETE", "/v1/subscriptions/sub_1", {"invoice_now": False, "prorate": False}) in stripe.calls
    assert role_of(db) is None
    stored = db[service.SUBSCRIPTIONS].find_one({"_id": "sub_1"})
    assert stored["status"] == "canceled" and stored["ended_reason"] == "charge refunded"


def test_a_dispute_is_flagged_and_only_a_lost_one_ends_the_plan(client, stripe, db, user):
    _paying(client, stripe, db)
    stripe.objects["/v1/charges/ch_1"] = {"id": "ch_1", "customer": "cus_1", "refunded": False}
    stripe.objects["/v1/disputes/du_1"] = {"id": "du_1", "charge": "ch_1", "status": "needs_response"}
    send(client, event("charge.dispute.created", "du_1", event_id="evt_d1"))
    assert db[service.CUSTOMERS].find_one({"_id": "u1"})["disputes"] == ["du_1"] and role_of(db)

    stripe.objects["/v1/disputes/du_1"]["status"] = "won"
    send(client, event("charge.dispute.closed", "du_1", event_id="evt_d2"))
    assert role_of(db)

    stripe.objects["/v1/disputes/du_1"]["status"] = "lost"
    send(client, event("charge.dispute.closed", "du_1", event_id="evt_d3"))
    assert role_of(db) is None
    assert db[service.SUBSCRIPTIONS].find_one({"_id": "sub_1"})["ended_reason"] == "dispute lost"


def test_trial_claims_expire(db):
    import importlib
    importlib.import_module("migrations.versions.0063_trial_claims").up(db)
    info = db[service.TRIAL_CLAIMS].index_information()["ttl_trial_claims"]
    assert info["expireAfterSeconds"] == 0


# ---------------------------------------------------------------- SF-041: the Stripe customer at erasure

def test_erasure_deletes_a_stripe_customer_that_never_paid(client, stripe, db, headers):
    customer(db)
    stripe.invoices = [{"id": "in_draft", "customer": "cus_1", "status": "draft"}]
    assert client.delete("/users/u1", headers=headers, json={"password": "secret123"}).status_code == 200
    assert ("DELETE", "/v1/customers/cus_1", {}) in stripe.calls
    assert not stripe.posted("/v1/customers/cus_1")


def test_erasure_keeps_a_paying_customer_for_the_invoices_but_strips_who_it_was(client, stripe, db, headers):
    customer(db)
    stripe.subscriptions = [subscription()]
    stripe.invoices = [{"id": "in_1", "customer": "cus_1", "status": "paid"}]
    assert client.delete("/users/u1", headers=headers, json={"password": "secret123"}).status_code == 200
    assert "cus_1" not in stripe.deleted_customers
    update = stripe.posted("/v1/customers/cus_1")[0]
    assert update["metadata"] == {"user_id": ""} and update["email"] == "" and update["name"] == ""
    assert update["address"] == "" and update["phone"] == ""
    encoded = dict(stripe_api.encode(update))          # Stripe clears a field sent empty
    assert encoded["metadata[user_id]"] == "" and encoded["email"] == ""


def test_retention_erasure_also_forgets_the_customer(stripe, db, user):
    from util.account_deletion import erase_user_data
    customer(db)
    db.users.delete_one({"_id": "u1"})
    with APP.app_context():
        erase_user_data(db, "u1", "k")
    assert "cus_1" in stripe.deleted_customers
