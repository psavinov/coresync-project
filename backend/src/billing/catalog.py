"""What we sell (plan 10 §10.2), in code: plans, prices per interval and currency, trials, and how VAT is charged.

`scripts/stripe_sync.py` turns this into Stripe products, prices (EUR with a USD currency option), the Stripe Tax
settings and registration, and the Customer Portal configuration, then records the Stripe ids in `plans_catalog` / `billing_settings`. Change a
price here and re-run the sync: a new Stripe price takes over the lookup key and the old one is archived.

Amounts are minor units (cents) and **include VAT** where VAT applies (B2C prices in the EU are shown with VAT,
§10.4): prices are tax-inclusive, so Stripe Tax splits the VAT out of the price on the invoice instead of adding it.
Where no VAT applies (outside the EU, the Canary Islands, Ceuta, Melilla) the same price is charged without VAT.
"""

PRIMARY_CURRENCY = "eur"
CURRENCIES = ("eur", "usd")
INTERVALS = ("month", "year")
GRACE_DAYS = 3                    # a paid role outlives the billing period by this much (late renewals, retries)

# Owner decision 2026-12-14: B-045's $7.99 a month, in EUR first with USD as a currency option at the same number;
# yearly is ten months' price (two months free), with a 14-day trial that collects a card.
PLANS = {
    "premium": {"role": "premium", "prices": {"month": {"eur": 799, "usd": 799}, "year": {"eur": 7999, "usd": 7999}},
                "trial_days": 14},
}

# No longer sold (I-07.15, 2026-12-23) → the plan it counts as. A subscription still on such a price keeps its price and
# gets that plan's role; `stripe_sync` archives the product and prices so nobody can buy them again.
RETIRED_PLANS = {"advanced": "premium"}

# VAT (E-10.03, owner decision 2026-12-14): the seller is a Spanish autónomo; Stripe Tax calculates the tax from
# the customer's billing address. Consumers only for now (no VAT-number collection: the reverse charge for EU
# businesses needs ROI registration first).
#   small_seller  cross-border EU B2C digital sales under €10,000 a year (current or previous year): Spanish IVA
#                 (21 %) for every EU consumer (Directive 2006/112/EC art. 59c; LIVA art. 70.Uno.4º / 73)
#   oss_union     past the threshold (or by choice, binding two years): each consumer's own country's VAT, declared
#                 through the Union OSS (modelo 035 to register, 369 quarterly). Switch here and re-run the sync.
# Outside the EU and in the Canary Islands, Ceuta and Melilla the supply isn't subject to Spanish IVA: no VAT.
TAX_COUNTRY = "ES"
VAT_SCHEME = "small_seller"
TAX_CODE = "txcd_10103000"        # Stripe tax code: software as a service, personal use


def lookup_key(plan, interval):
    return f"coresync_{plan}_{interval}"


def current_plan(name):
    """The plan a name stands for today (a retired plan's successor), or None for an unknown one."""
    name = RETIRED_PLANS.get(name, name)
    return name if name in PLANS else None


def plan_for_lookup_key(key):
    """(plan, interval) for one of our price lookup keys, retired ones included, or (None, None)."""
    for plan in (*PLANS, *RETIRED_PLANS):
        for interval in INTERVALS:
            if key == lookup_key(plan, interval):
                return current_plan(plan), interval
    return None, None
