"""`/email/unsubscribe` (I-11.09): no login; the signed token identifies the user and the category."""
from html import escape

from flask import Blueprint, request

from db.connection import get_db
from email_delivery import unsubscribe

bp = Blueprint("unsubscribe", __name__)

PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex">
<title>{title}</title></head><body style="font-family:system-ui,sans-serif;max-width:32rem;margin:3rem auto;padding:0 1rem">
<h1>{title}</h1><p>{body}</p>{form}</body></html>"""
# SF-044: the API's default CSP has `form-action 'none'`, which blocked this page's own button. The page allows a form
# posting back to this origin and its inline style; still no scripts, no framing, no other content.
PAGE_CSP = ("default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'; "
            "base-uri 'none'")
NAMES = {"marketing": "product news", "digest": "digest", "reminders": "reminder", "product": "product update"}


def _page(title, body, form="", status=200):
    return PAGE.format(title=escape(title), body=escape(body), form=form), status, {
        "Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store", "Referrer-Policy": "no-referrer",
        "Content-Security-Policy": PAGE_CSP}


def _invalid():
    return _page("Link not valid", "This unsubscribe link is not valid. You can change email settings in the app.",
                 status=400)


@bp.route("/email/unsubscribe", methods=["GET"])
def confirm_page():
    token = request.args.get("t", "")
    found = unsubscribe.read_token(token)
    if found is None:
        return _invalid()
    form = (f'<form method="post" action="?t={escape(token)}"><input type="hidden" name="List-Unsubscribe" '
            'value="One-Click"><button type="submit">Unsubscribe</button></form>')
    return _page("Unsubscribe?", f"Stop {NAMES[found[1]]} emails from CoreSync?", form)


@bp.route("/email/unsubscribe", methods=["POST"])
def one_click():
    found = unsubscribe.read_token(request.args.get("t") or request.form.get("t"))
    if found is None or not unsubscribe.apply(get_db(), *found):
        return _invalid()
    return _page("You're unsubscribed", f"You won't get {NAMES[found[1]]} emails any more. "
                 "Account and security emails are still sent. You can turn this back on in Settings.")
