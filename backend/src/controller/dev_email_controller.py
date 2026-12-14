"""Email previews for development (plans/11 I-11.02). Registered only when DEV_MODE=true.

    http://localhost:8000/dev/emails                    list of templates
    http://localhost:8000/dev/emails/<name>?lang=ru     HTML preview (add &format=text for plain text)

Sample parameters come from SAMPLE_PARAMS; any query-string value overrides them.
"""
import html as html_lib

from flask import Blueprint, Response, abort, request

from email_delivery.templates import TemplateNotFound, available_templates, render_parts

bp = Blueprint("dev_email", __name__)

SAMPLE_PARAMS = {
    "verify_email": {"name": "Ada", "link": "http://localhost:3000/verify-email?token=sample"},
    "reset_password": {"name": "Ada", "link": "http://localhost:3000/reset-password?token=sample"},
    "confirm_email_change": {"name": "Ada", "new_email": "ada.new@example.com",
                             "link": "http://localhost:3000/confirm-email?token=sample"},
    "email_change_requested": {"name": "Ada", "new_email": "ada.new@example.com", "old_email": "ada@example.com",
                               "time": "25 Nov 2026, 18:04 UTC",
                               "link": "http://localhost:3000/cancel-email-change?token=sample",
                               "reset_link": "http://localhost:3000/forgot-password"},
    "email_changed": {"name": "Ada", "new_email": "ada.new@example.com", "time": "25 Nov 2026, 18:04 UTC",
                      "support_email": "security@coresync.me"},
    "new_login": {"name": "Ada", "time": "25 Nov 2026, 18:04 (Europe/Madrid)", "device": "Firefox on macOS",
                  "sessions_link": "http://localhost:3000/settings/security"},
    "security_factor_changed": {"name": "Ada", "change": "a passkey was added", "time": "25 Nov 2026, 18:04 UTC",
                                "device": "Firefox on macOS", "link": "http://localhost:3000/settings/security"},
    "password_changed": {"name": "Ada", "time": "25 Nov 2026, 18:04 (Europe/Madrid)",
                         "link": "http://localhost:3000/forgot-password"},
    "account_inactive": {"name": "Ada", "date": "26 Dec 2026", "link": "http://localhost:3000/?login=1"},
    "digest": {"name": "Ada", "period": "this week", "lines": ["Reminder: Call mom", "Your weekly report is ready"],
               "link": "http://localhost:3000/app", "settings_link": "http://localhost:3000/settings/notifications"},
    "reminder_due": {"name": "Ada", "summary": "Call mom", "link": "http://localhost:3000/app",
                     "settings_link": "http://localhost:3000/settings/notifications"},
    "support_reply": {"name": "Ada", "ticket_subject": "Can't add a goal", "ticket_ref": "T7K2Q9",
                      "reply": "Thanks for the report!\nIt's fixed in today's release.", "link": "http://localhost:3000/help"},
    "billing_payment_failed": {"name": "Ada", "plan": "Premium", "amount": "€7.99", "retry_date": "17 Jan 2027",
                               "grace_date": "17 Jan 2027", "link": "http://localhost:3000/settings/subscription"},
    "billing_receipt": {"name": "Ada", "plan": "Premium", "amount": "€7.99", "renewal_date": "14 Feb 2027",
                        "invoice_link": "https://invoice.stripe.com/i/sample",
                        "link": "http://localhost:3000/settings/subscription"},
    "billing_trial_ending": {"name": "Ada", "plan": "Premium", "trial_end": "28 Dec 2026", "amount": "€7.99",
                             "link": "http://localhost:3000/settings/subscription"},
}


@bp.route("/dev/emails", methods=["GET"])
def list_emails():
    items = "".join(f'<li><a href="/dev/emails/{n}">{n}</a> '
                    + " ".join(f'<a href="/dev/emails/{n}?lang={lang}">{lang}</a>' for lang in ("en", "ru", "es"))
                    + "</li>" for n in available_templates())
    return Response(f"<h1>Email templates</h1><ul>{items}</ul>", content_type="text/html; charset=utf-8")


@bp.route("/dev/emails/<name>", methods=["GET"])
def preview_email(name):
    if name not in available_templates():
        abort(404)
    params = {**SAMPLE_PARAMS.get(name, {}), **{k: v for k, v in request.args.items() if k not in ("lang", "format")}}
    try:
        subject, text, html, lang = render_parts(name, request.args.get("lang", "en"), params)
    except TemplateNotFound:
        abort(404)
    if request.args.get("format") == "text" or html is None:
        return Response(f"Subject: {subject}\n\n{text}", content_type="text/plain; charset=utf-8")
    banner = (f'<div style="font:13px sans-serif;background:#FEF3C7;padding:8px">Preview · {html_lib.escape(name)} · '
              f'{lang} · subject: <b>{html_lib.escape(subject)}</b></div>')
    return Response(banner + html, content_type="text/html; charset=utf-8")
