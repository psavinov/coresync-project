"""`python -m scripts.stripe_lifecycle --email you@example.com` (run from backend/src): E-10.19 lifecycle check.

Runs subscription scenarios in the Stripe sandbox on **test clocks** (simulated time) against a running local stack
(API + worker with STRIPE_SECRET_KEY, and `stripe listen --forward-to localhost:8000/api/v1/billing/webhook`), then
asserts what CoreSync's database shows for the given user:

* renewal   Advanced monthly → role granted; the clock passes the period end → paid renewal, role extended
* failure   Advanced monthly; the card starts failing; the renewal fails → past_due, role kept (grace), dunning
            email; cancelling → role ended
* trial     Premium with a 14-day trial → trialing with the role; the clock passes the trial → active, paid
* tax       what Stripe Tax charges on Premium monthly (€7.99, VAT included) by customer location: Spanish IVA 21 %
            for EU consumers (small seller), none outside the EU, in the Canary Islands, Ceuta or Melilla

Uses the user's account (pick a test account); scenarios end cancelled and the test clocks are deleted (with their
customers). `--via-cli` sends the Stripe requests through the logged-in Stripe CLI.
"""
import argparse
import sys
import time

from billing import catalog, service, stripe_api

DAY = 86400


class Run:
    def __init__(self, config, db, user, out=print, timeout=60):
        self.config, self.db, self.user, self.out, self.timeout = config, db, user, out, timeout
        self.clocks, self.failures = [], []

    def call(self, method, path, params=None):
        return stripe_api.call(method, path, params, config=self.config)

    def check(self, what, ok):
        self.out(f"  {'✔' if ok else '✘'} {what}")
        if not ok:
            self.failures.append(what)

    def wait(self, what, predicate):
        deadline = time.time() + self.timeout
        while time.time() < deadline:
            if predicate():
                self.check(what, True)
                return True
            time.sleep(1)
        self.check(f"{what} (gave up after {self.timeout} s: is the worker running and `stripe listen` forwarding?)",
                   False)
        return False

    # ------------------------------------------------------------ stripe helpers
    def clock(self, name):
        clock = self.call("POST", "/v1/test_helpers/test_clocks", {"frozen_time": int(time.time()), "name": name})
        self.clocks.append(clock["id"])
        return clock

    def advance(self, clock, seconds):
        target = clock["frozen_time"] + seconds
        self.call("POST", f"/v1/test_helpers/test_clocks/{clock['id']}/advance", {"frozen_time": target})
        deadline = time.time() + 120
        while time.time() < deadline:
            state = self.call("GET", f"/v1/test_helpers/test_clocks/{clock['id']}")
            if state.get("status") == "ready":
                clock["frozen_time"] = target
                return
            time.sleep(2)
        raise RuntimeError("the test clock didn't finish advancing")

    def customer(self, clock, card="pm_card_visa"):
        return self.call("POST", "/v1/customers", {
            "email": self.user["email"], "test_clock": clock["id"], "payment_method": card,
            "invoice_settings": {"default_payment_method": card},
            "address": {"country": "ES", "postal_code": "28001", "city": "Madrid"},
            "metadata": {"user_id": self.user["_id"]}})

    def price_id(self, plan, interval="month"):
        return self.db[service.CATALOG].find_one({"_id": plan})["prices"][interval]["price_id"]

    def subscribe(self, cust, plan, interval="month", trial_days=0):
        params = {"customer": cust["id"], "items": [{"price": self.price_id(plan, interval)}],
                  "automatic_tax": {"enabled": True}, "metadata": {"user_id": self.user["_id"], "plan": plan}}
        if trial_days:
            params["trial_period_days"] = trial_days
        return self.call("POST", "/v1/subscriptions", params)

    # ------------------------------------------------------------ local state
    def local(self, sub_id):
        return self.db[service.SUBSCRIPTIONS].find_one({"_id": sub_id}) or {}

    def role(self, plan):
        live = self.db.role_assignments.find_one({"user_id": self.user["_id"], "role": catalog.PLANS[plan]["role"],
                                                 "active": True})
        return live if live and live.get("source") == "billing" else None

    # ------------------------------------------------------------ scenarios
    def renewal(self):
        self.out("renewal")
        clock = self.clock("coresync renewal")
        cust = self.customer(clock)
        sub = self.subscribe(cust, "advanced")
        self.wait("subscription active and Advanced granted", lambda: self.local(sub["id"]).get("status") == "active"
                  and self.role("advanced"))
        before = self.local(sub["id"]).get("current_period_end")
        self.advance(clock, 32 * DAY)
        self.wait("renewed: period end moved on and the role extended", lambda: (
            self.local(sub["id"]).get("current_period_end") or before) > before
            and self.role("advanced") and self.role("advanced")["expires_at"] > before)
        self.call("DELETE", f"/v1/subscriptions/{sub['id']}")
        self.wait("cancelled: role ended", lambda: not self.role("advanced"))

    def failure(self):
        self.out("failed payment")
        clock = self.clock("coresync failed payment")
        cust = self.customer(clock)
        sub = self.subscribe(cust, "advanced")
        self.wait("subscription active and Advanced granted", lambda: self.role("advanced"))
        expires = self.role("advanced")["expires_at"] if self.role("advanced") else None
        failing = self.call("POST", "/v1/payment_methods/pm_card_chargeCustomerFail/attach", {"customer": cust["id"]})
        self.call("POST", f"/v1/customers/{cust['id']}", {"invoice_settings": {"default_payment_method": failing["id"]}})
        self.advance(clock, 32 * DAY)
        self.wait("renewal failed: past_due", lambda: self.local(sub["id"]).get("status") == "past_due")
        self.check("role kept during the grace period, expiry unchanged",
                   bool(self.role("advanced")) and self.role("advanced")["expires_at"] == expires)
        self.check("dunning email processed (invoice.payment_failed)", self.db[service.EVENTS].count_documents(
            {"type": "invoice.payment_failed", "processed_at": {"$ne": None}}) > 0)
        self.call("DELETE", f"/v1/subscriptions/{sub['id']}")
        self.wait("cancelled: role ended", lambda: not self.role("advanced"))

    def trial(self):
        self.out("trial")
        clock = self.clock("coresync trial")
        cust = self.customer(clock)
        sub = self.subscribe(cust, "premium", trial_days=catalog.PLANS["premium"]["trial_days"] or 14)
        self.wait("trialing with Premium", lambda: self.local(sub["id"]).get("status") == "trialing"
                  and self.role("premium"))
        self.advance(clock, 15 * DAY)
        self.wait("trial converted: active and paid", lambda: self.local(sub["id"]).get("status") == "active")
        self.check("invoice paid after the trial", self.db[service.EVENTS].count_documents(
            {"type": "invoice.paid", "processed_at": {"$ne": None}}) > 0)
        self.call("DELETE", f"/v1/subscriptions/{sub['id']}")
        self.wait("cancelled: role ended", lambda: not self.role("premium"))

    TAX_CASES = (           # (where, address, expected VAT in cents on €7.99 VAT-inclusive)
        ("Spain, Madrid", {"country": "ES", "postal_code": "28001"}, 139),
        ("France (EU consumer, small seller: Spanish IVA)", {"country": "FR", "postal_code": "75001"}, 139),
        ("Germany (EU consumer, small seller: Spanish IVA)", {"country": "DE", "postal_code": "10115"}, 139),
        ("Canary Islands", {"country": "ES", "postal_code": "35001"}, 0),
        ("Ceuta", {"country": "ES", "postal_code": "51001"}, 0),
        ("Melilla", {"country": "ES", "postal_code": "52001"}, 0),
        ("United States", {"country": "US", "postal_code": "10001", "state": "NY"}, 0),
        ("Russia", {"country": "RU", "postal_code": "101000"}, 0),
    )

    def tax(self):
        self.out("tax (Premium monthly, €7.99 VAT included)")
        for where, address, expected in self.TAX_CASES:
            cust = self.call("POST", "/v1/customers", {"address": address, "email": self.user["email"],
                                                       "metadata": {"coresync_tax_probe": "1"}})
            try:
                preview = self.call("POST", "/v1/invoices/create_preview", {
                    "customer": cust["id"], "automatic_tax": {"enabled": True}, "currency": "eur",
                    "subscription_details": {"items": [{"price": self.price_id("premium")}]}})
                taxes = preview.get("total_taxes") or []
                vat = sum(t.get("amount") or 0 for t in taxes)
                reasons = sorted({t.get("taxability_reason") for t in taxes if t.get("taxability_reason")})
                self.check(f"{where}: total {preview.get('total')}, VAT {vat} (expected {expected}) {reasons or ''}",
                           preview.get("total") == 799 and vat == expected)
            finally:
                self.call("DELETE", f"/v1/customers/{cust['id']}")

    def cleanup(self):
        for clock_id in self.clocks:
            try:
                self.call("DELETE", f"/v1/test_helpers/test_clocks/{clock_id}")
            except stripe_api.StripeError as exc:
                self.out(f"could not delete test clock {clock_id}: {exc}")


SCENARIOS = ("renewal", "failure", "trial", "tax")


def main(argv=None, db=None, config=None, out=print):
    parser = argparse.ArgumentParser(prog="python -m scripts.stripe_lifecycle", description=__doc__.splitlines()[0])
    parser.add_argument("--email", required=True, help="the local test account the scenarios use")
    parser.add_argument("--scenario", choices=SCENARIOS, action="append", help="run only these (default: all)")
    parser.add_argument("--via-cli", action="store_true", help="Stripe requests through the logged-in Stripe CLI")
    parser.add_argument("--timeout", type=int, default=60, help="seconds to wait for each webhook-driven change")
    args = parser.parse_args(argv)
    if config is None:
        from config import load_config
        config = load_config()
    if args.via_cli:
        config = {**config, "stripe_via_cli": True}
    if not stripe_api.configured(config):
        out("STRIPE_SECRET_KEY isn't set (or use --via-cli after `stripe login`).")
        return 1
    if (config.get("stripe_secret_key") or "").startswith(("sk_live_", "rk_live_")):
        out("Refusing to run lifecycle scenarios with a live key.")
        return 1
    if db is None:
        from scripts._db import connect
        db = connect()
    user = db.users.find_one({"email": args.email.strip().lower()})
    if not user:
        out(f"No user with the email {args.email}.")
        return 1
    run = Run(config, db, user, out=out, timeout=args.timeout)
    try:
        for name in args.scenario or SCENARIOS:
            getattr(run, name)()
    finally:
        run.cleanup()
    out("all scenarios passed" if not run.failures else f"{len(run.failures)} check(s) failed")
    return 0 if not run.failures else 1


if __name__ == "__main__":
    sys.exit(main())
