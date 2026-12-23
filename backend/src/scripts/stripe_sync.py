"""`python -m scripts.stripe_sync` (run from backend/src): put `billing/catalog.py` into Stripe (plan 10, E-10.02/03).

Creates or updates, idempotently:

* a product per plan (`coresync_premium`); a retired plan's product and prices are archived (its subscriptions go on);
* a recurring price per plan and interval in EUR with a USD currency option, found by lookup key
  (`coresync_<plan>_<interval>`); a changed amount makes a new price take over the lookup key, the old one is archived;
* Stripe Tax: tax-inclusive prices and the SaaS tax code by default, and the Spanish VAT registration for
  `catalog.VAT_SCHEME` (small seller: Spanish IVA on all EU consumer sales; or Union OSS); old manual rates archived;
* the Customer Portal configuration (cancel at period end, plan switch between our prices, invoices, payment method);
* optionally (`--webhook-url https://…/api/v1/billing/webhook`) a webhook endpoint for the handled events; its signing
  secret is printed once: put it in STRIPE_WEBHOOK_SECRET. Locally use `stripe listen` instead.

Then records the ids in `plans_catalog` and `billing_settings`. Uses STRIPE_SECRET_KEY (a sandbox key locally).
`--dry-run` only reports what it would do.
"""
import argparse
import sys

from billing import catalog, service, stripe_api
from util.time_util import utcnow

PRODUCT_NAMES = {"premium": "CoreSync Premium"}
CANCEL_REASONS = ["too_expensive", "missing_features", "switched_service", "unused", "other"]


class Sync:
    def __init__(self, config, db, dry_run=False, out=print):
        self.config, self.db, self.dry_run, self.out = config, db, dry_run, out
        self.changes = 0

    def call(self, method, path, params=None):
        return stripe_api.call(method, path, params, config=self.config)

    def write(self, method, path, params, what):
        self.changes += 1
        if self.dry_run:
            self.out(f"would {what}")
            return {"id": f"dry_run_{self.changes}"}
        result = self.call(method, path, params)
        self.out(f"{what}: {result.get('id')}")
        return result

    # ------------------------------------------------------------ products and prices
    def product(self, plan):
        product_id = f"coresync_{plan}"
        try:
            product = self.call("GET", f"/v1/products/{product_id}")
        except stripe_api.StripeError as exc:
            if exc.status != 404:
                raise
            return self.write("POST", "/v1/products", {
                "id": product_id, "name": PRODUCT_NAMES[plan], "tax_code": catalog.TAX_CODE,
                "metadata": {"coresync_plan": plan}}, f"create product {product_id}")["id"]
        if product.get("name") != PRODUCT_NAMES[plan] or not product.get("active") \
                or product.get("tax_code") != catalog.TAX_CODE:
            self.write("POST", f"/v1/products/{product_id}", {"name": PRODUCT_NAMES[plan], "active": True,
                                                              "tax_code": catalog.TAX_CODE},
                       f"update product {product_id}")
        return product_id

    def price(self, plan, interval, product_id):
        key = catalog.lookup_key(plan, interval)
        amounts = catalog.PLANS[plan]["prices"][interval]
        found = self.call("GET", "/v1/prices", {"lookup_keys": [key], "expand": ["data.currency_options"]})
        current = (found.get("data") or [None])[0]
        if current and _same(current, amounts, interval, product_id):
            if current.get("tax_behavior") == "unspecified":    # set once: the amounts include VAT
                self.write("POST", f"/v1/prices/{current['id']}", {
                    "tax_behavior": "inclusive",
                    "currency_options": {cur: {"unit_amount": amount, "tax_behavior": "inclusive"}
                                         for cur, amount in amounts.items() if cur != catalog.PRIMARY_CURRENCY}},
                    f"make {key} tax-inclusive")
            return current["id"], []
        params = {
            "product": product_id, "currency": catalog.PRIMARY_CURRENCY, "unit_amount": amounts[catalog.PRIMARY_CURRENCY],
            "recurring": {"interval": interval}, "lookup_key": key, "transfer_lookup_key": True,
            "tax_behavior": "inclusive",
            "nickname": f"{PRODUCT_NAMES[plan]} ({interval}ly)", "metadata": {"coresync_plan": plan},
            "currency_options": {cur: {"unit_amount": amount, "tax_behavior": "inclusive"}
                                 for cur, amount in amounts.items()
                                 if cur != catalog.PRIMARY_CURRENCY},
        }
        created = self.write("POST", "/v1/prices", params, f"create price {key} {amounts}")
        previous = []
        if current:
            self.write("POST", f"/v1/prices/{current['id']}", {"active": False}, f"archive old price {current['id']}")
            previous.append(current["id"])
        return created["id"], previous

    def retire(self, plan):
        """I-07.15: nobody can buy the plan any more. Subscriptions on its prices keep renewing at Stripe."""
        product_id = f"coresync_{plan}"
        try:
            product = self.call("GET", f"/v1/products/{product_id}")
        except stripe_api.StripeError as exc:
            if exc.status == 404:                     # never synced to this Stripe account
                return
            raise
        for price in stripe_api.list_all("/v1/prices", {"product": product_id, "active": True}, config=self.config):
            self.write("POST", f"/v1/prices/{price['id']}", {"active": False}, f"archive {price.get('lookup_key') or price['id']}")
        if product.get("active"):
            self.write("POST", f"/v1/products/{product_id}", {"active": False}, f"archive product {product_id}")

    # ------------------------------------------------------------ VAT (Stripe Tax)
    def tax(self):
        """Stripe Tax: inclusive prices by default, our tax code, and the Spanish registration for VAT_SCHEME."""
        settings = self.call("GET", "/v1/tax/settings")
        defaults = settings.get("defaults") or {}
        office = ((settings.get("head_office") or {}).get("address") or {}).get("country")
        if defaults.get("tax_behavior") != "inclusive" or defaults.get("tax_code") != catalog.TAX_CODE \
                or office != catalog.TAX_COUNTRY:
            params = {"defaults": {"tax_behavior": "inclusive", "tax_code": catalog.TAX_CODE}}
            if office != catalog.TAX_COUNTRY:
                params["head_office"] = {"address": {"country": catalog.TAX_COUNTRY}}
            settings = self.write("POST", "/v1/tax/settings", params, "update Stripe Tax settings")
        if not self.dry_run and settings.get("status") != "active":
            self.out(f"Stripe Tax isn't active yet: {settings.get('status_details')}")

        wanted = _registration_options(catalog.VAT_SCHEME)
        registration = None
        for reg in stripe_api.list_all("/v1/tax/registrations", {"status": "active"}, config=self.config):
            if reg.get("country") != catalog.TAX_COUNTRY:
                continue
            if _same_registration(reg, catalog.VAT_SCHEME) and not registration:
                registration = reg["id"]
            else:
                self.write("POST", f"/v1/tax/registrations/{reg['id']}", {"expires_at": "now"},
                           f"end tax registration {reg['id']} ({_scheme_of(reg)})")
        if not registration:
            registration = self.write("POST", "/v1/tax/registrations", {
                "country": catalog.TAX_COUNTRY, "active_from": "now", "country_options": wanted},
                f"register {catalog.TAX_COUNTRY} VAT ({catalog.VAT_SCHEME})")["id"]

        # Before Stripe Tax (2026-12-14) VAT came from manual tax rates: archive any left over.
        for rate in stripe_api.list_all("/v1/tax_rates", {"active": True}, config=self.config):
            if (rate.get("metadata") or {}).get("coresync_vat"):
                self.write("POST", f"/v1/tax_rates/{rate['id']}", {"active": False},
                           f"archive manual VAT rate {rate.get('country')}")
        return {"provider": "stripe_tax", "country": catalog.TAX_COUNTRY, "vat_scheme": catalog.VAT_SCHEME,
                "registration": registration, "tax_code": catalog.TAX_CODE}

    # ------------------------------------------------------------ portal
    def portal(self, prices, app_url):
        params = {
            "business_profile": {"headline": "CoreSync: manage your plan"},
            "default_return_url": f"{app_url}/settings/subscription",
            "features": {
                "customer_update": {"enabled": True, "allowed_updates": ["address", "name"]},
                "invoice_history": {"enabled": True},
                "payment_method_update": {"enabled": True},
                # Click to cancel (plan 10 §10.5): as easy as signing up, effective at the end of the paid period.
                "subscription_cancel": {"enabled": True, "mode": "at_period_end", "proration_behavior": "none",
                                        "cancellation_reason": {"enabled": True, "options": CANCEL_REASONS}},
                "subscription_update": {"enabled": True, "default_allowed_updates": ["price"],
                                        "proration_behavior": "create_prorations",
                                        "products": [{"product": f"coresync_{plan}", "prices": list(by_interval.values())}
                                                     for plan, by_interval in prices.items()]},
            },
        }
        if app_url.startswith("https://"):
            params["business_profile"].update({"privacy_policy_url": f"{app_url}/privacy",
                                               "terms_of_service_url": f"{app_url}/terms"})
        current = (self.db[service.SETTINGS].find_one({"_id": service.SETTINGS_ID}) or {}).get("portal_configuration")
        if current:
            try:
                return self.write("POST", f"/v1/billing_portal/configurations/{current}", params,
                                  "update portal configuration")["id"]
            except stripe_api.StripeError as exc:
                if exc.status != 404:
                    raise
        return self.write("POST", "/v1/billing_portal/configurations", params, "create portal configuration")["id"]

    def webhook(self, url):
        for endpoint in stripe_api.list_all("/v1/webhook_endpoints", config=self.config):
            if endpoint.get("url") == url:
                self.out(f"webhook endpoint for {url} exists: {endpoint['id']} (its secret is in the dashboard)")
                return
        created = self.write("POST", "/v1/webhook_endpoints", {
            "url": url, "enabled_events": list(service.HANDLED_EVENTS),
            "api_version": self.config.get("stripe_api_version") or stripe_api.DEFAULT_API_VERSION,
            "description": "CoreSync billing"}, f"create webhook endpoint {url}")
        if created.get("secret"):
            self.out(f"STRIPE_WEBHOOK_SECRET={created['secret']}  (shown once: store it in the secret store)")

    # ------------------------------------------------------------ all
    def run(self, webhook_url=None):
        app_url = (self.config.get("app_base_url") or "http://localhost:3000").rstrip("/")
        prices, catalog_docs = {}, []
        for plan, spec in catalog.PLANS.items():
            product_id = self.product(plan)
            prices[plan] = {}
            entries = {}
            for interval in catalog.INTERVALS:
                price_id, previous = self.price(plan, interval, product_id)
                prices[plan][interval] = price_id
                stored = ((self.db[service.CATALOG].find_one({"_id": plan}) or {}).get("prices") or {}).get(interval) or {}
                entries[interval] = {"price_id": price_id, "lookup_key": catalog.lookup_key(plan, interval),
                                     "amounts": spec["prices"][interval],
                                     "previous_price_ids": sorted(set(stored.get("previous_price_ids") or []) | set(previous))}
            catalog_docs.append({"_id": plan, "stripe_product_id": product_id, "role": spec["role"],
                                 "trial_days": spec["trial_days"], "prices": entries, "active": True})
        tax = self.tax()
        for plan in catalog.RETIRED_PLANS:
            self.retire(plan)
        portal = self.portal(prices, app_url)
        if webhook_url:
            self.webhook(webhook_url)
        if self.dry_run:
            self.out(f"dry run: {self.changes} change(s) not made")
            return
        now = utcnow()
        for doc in catalog_docs:
            self.db[service.CATALOG].replace_one({"_id": doc["_id"]}, {**doc, "synced_at": now}, upsert=True)
        self.db[service.CATALOG].update_many({"_id": {"$nin": list(catalog.PLANS)}}, {"$set": {"active": False}})
        self.db[service.SETTINGS].replace_one({"_id": service.SETTINGS_ID}, {
            "_id": service.SETTINGS_ID, "tax": tax, "portal_configuration": portal,
            "livemode": (self.config.get("stripe_secret_key") or "").startswith(("sk_live_", "rk_live_")),
            "synced_at": now},
            upsert=True)
        self.out(f"synced {len(catalog_docs)} plans, VAT {tax['vat_scheme']} ({tax['registration']}), portal {portal}; "
                 f"{self.changes} change(s) in Stripe")


def _registration_options(scheme):
    country = catalog.TAX_COUNTRY.lower()
    if scheme == "oss_union":
        return {country: {"type": "oss_union"}}
    return {country: {"type": "standard", "standard": {"place_of_supply_scheme": scheme}}}


def _scheme_of(reg):
    options = (reg.get("country_options") or {}).get(catalog.TAX_COUNTRY.lower()) or {}
    if options.get("type") == "standard":
        return (options.get("standard") or {}).get("place_of_supply_scheme") or "standard"
    return options.get("type")


def _same_registration(reg, scheme):
    return _scheme_of(reg) == scheme


def _same(price, amounts, interval, product_id):
    if not price.get("active") or (price.get("recurring") or {}).get("interval") != interval:
        return False
    if price.get("tax_behavior") not in ("inclusive", "unspecified"):
        return False
    if price.get("product") != product_id or price.get("currency") != catalog.PRIMARY_CURRENCY:
        return False
    if price.get("unit_amount") != amounts[catalog.PRIMARY_CURRENCY]:
        return False
    options = price.get("currency_options") or {}
    return all((options.get(cur) or {}).get("unit_amount") == amount for cur, amount in amounts.items())


def main(argv=None, db=None, config=None, out=print):
    parser = argparse.ArgumentParser(prog="python -m scripts.stripe_sync", description=__doc__.splitlines()[0])
    parser.add_argument("--dry-run", action="store_true", help="report the changes without making them")
    parser.add_argument("--webhook-url", help="also create a webhook endpoint (deployed environments)")
    parser.add_argument("--via-cli", action="store_true",
                        help="send the requests through the logged-in Stripe CLI instead of STRIPE_SECRET_KEY")
    args = parser.parse_args(argv)
    if config is None:
        from config import load_config
        config = load_config()
    if args.via_cli:
        config = {**config, "stripe_via_cli": True}
    if not stripe_api.configured(config):
        out("STRIPE_SECRET_KEY isn't set (or use --via-cli after `stripe login`).")
        return 1
    if db is None:
        from scripts._db import connect
        db = connect()
    Sync(config, db, dry_run=args.dry_run, out=out).run(webhook_url=args.webhook_url)
    return 0


if __name__ == "__main__":
    sys.exit(main())
