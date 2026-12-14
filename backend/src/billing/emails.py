"""Billing emails (E-10.15): failed payment (dunning), receipt, trial ending; en/ru/es, transactional.

Sent from webhook processing after the subscription is synced. Never raise: a missing address or a template problem
is logged and the event still counts as processed (the role change is what matters).
"""
import logging

from email_delivery.outbox import send_email_later
from util.time_util import format_email_date

log = logging.getLogger(__name__)

LANGS = ("en", "ru", "es")
SYMBOLS = {"eur": "€", "usd": "$"}


def money(amount, currency, lang):
    """2.99 € (es/ru) or €2.99 (en); `amount` in minor units."""
    if amount is None:
        return ""
    currency = (currency or "").lower()
    number = f"{amount / 100:,.2f}"
    symbol = SYMBOLS.get(currency, currency.upper())
    if lang == "en":
        return f"{symbol}{number}"
    number = number.replace(",", " ").replace(".", ",")
    return f"{number} {symbol}"


def _user(db, user_id):
    user = db.users.find_one({"_id": user_id}, {"email": 1, "name": 1, "language": 1})
    if not user or not user.get("email"):
        return None, None
    return user, (user.get("language") if user.get("language") in LANGS else "en")


def _plan_name(db, plan):
    return (db.roles.find_one({"_id": plan}, {"name": 1}) or {}).get("name") or (plan or "").title()


def _link(path):
    from auth.verification import app_link
    return app_link(path)


def _send(db, template, sub, extra):
    try:
        user, lang = _user(db, sub["user_id"])
        if not user:
            return
        params = {"name": user.get("name") or "", "plan": _plan_name(db, sub.get("plan")),
                  "link": _link("/settings/subscription")}
        params.update(extra(lang))
        send_email_later(template, user["email"], lang, params, category="transactional")
    except Exception:
        log.exception("could not send the %s email", template)


def payment_failed(db, sub, invoice):
    def extra(lang):
        retry = invoice.get("next_payment_attempt")
        from billing.service import _ts
        return {"amount": money(invoice.get("amount_due"), invoice.get("currency"), lang),
                "retry_date": format_email_date(_ts(retry), lang) if retry else "",
                "grace_date": format_email_date(sub["current_period_end"], lang) if sub.get("current_period_end") else ""}
    _send(db, "billing_payment_failed", sub, extra)


def receipt(db, sub, invoice):
    def extra(lang):
        return {"amount": money(invoice.get("amount_paid"), invoice.get("currency"), lang),
                "invoice_link": invoice.get("hosted_invoice_url") or "",
                "renewal_date": format_email_date(sub["current_period_end"], lang) if sub.get("current_period_end") else ""}
    _send(db, "billing_receipt", sub, extra)


def trial_ending(db, sub):
    def extra(lang):
        return {"trial_end": format_email_date(sub["trial_end"], lang) if sub.get("trial_end") else "",
                "amount": money(sub.get("amount"), sub.get("currency"), lang)}
    _send(db, "billing_trial_ending", sub, extra)
