"""In-app feedback widget (I-14.12, plans/14 §14.4): "Send feedback / Report a bug / Request a feature".

    POST /api/v1/support/tickets  {type: "feedback" | "bug" | "feature", body, subject?, context?, screenshot?}
        → 201 {"_id", "ref", "status"}

The ticket goes into `support_tickets` (`support.service.create_ticket`, source `widget`) under the signed-in
account. `context` keeps only app_version / route / locale / theme / request_id (no other PII); `screenshot` is an
optional `data:image/png|jpeg|webp;base64,…` URL of at most 2 MB, stored with the ticket and served to staff only
(`GET /api/v1/admin/tickets/<id>/attachments/<attachment id>`).
"""
import json

from flask import g, request, Blueprint

from db.connection import get_db
from decorator.returns_json import returns_json
from decorator.token_required import token_required
from support.service import MAX_BODY, MAX_SCREENSHOT, InvalidScreenshot, create_ticket, decode_screenshot
from util.http import error, json_body
from util.rate_limit import rate_limit
from util.idempotency import idempotent

bp = Blueprint("support", __name__)
WIDGET_TYPES = ("feedback", "bug", "feature")
MAX_REQUEST = MAX_SCREENSHOT * 4 // 3 + 64 * 1024      # base64 screenshot + the rest


def _subject(body):
    first = body.strip().splitlines()[0] if body.strip() else ""
    return first if len(first) <= 80 else first[:79].rstrip() + "…"


@bp.route("/api/v1/support/tickets", methods=["POST"])
@returns_json
@token_required
@rate_limit(10, 3600, "support_ticket")
@idempotent                                  # I-15.05
def create_widget_ticket():
    if (request.content_length or 0) > MAX_REQUEST:
        return error(413, "The feedback is too large (screenshots up to 2 MB).", code="PAYLOAD_TOO_LARGE")
    body = json_body()
    kind, text = body.get("type"), body.get("body")
    if kind not in WIDGET_TYPES:
        return error(400, "Unknown feedback type.", code="VALIDATION_ERROR", fields=[{"field": "type", "rule": "enum"}])
    if not isinstance(text, str) or not text.strip() or len(text) > MAX_BODY:
        return error(400, f"Please describe it (at most {MAX_BODY} characters).", code="VALIDATION_ERROR",
                     fields=[{"field": "body", "rule": "required"}])
    subject = body.get("subject")
    if subject is not None and not isinstance(subject, str):
        return error(400, "`subject` must be text.", code="VALIDATION_ERROR", fields=[{"field": "subject", "rule": "type"}])
    context = body.get("context") or {}
    if not isinstance(context, dict):
        return error(400, "`context` must be an object.", code="VALIDATION_ERROR",
                     fields=[{"field": "context", "rule": "type"}])
    context = {k: v for k, v in context.items() if isinstance(v, (str, int, float))}
    attachments = []
    if body.get("screenshot"):
        try:
            attachments.append(decode_screenshot(body["screenshot"]))
        except InvalidScreenshot:
            return error(400, "The screenshot must be a PNG, JPEG or WebP image of at most 2 MB.",
                         code="VALIDATION_ERROR", fields=[{"field": "screenshot", "rule": "image"}])
    user = g.current_user
    ticket = create_ticket(get_db(), email=user.get("email"), subject=(subject or "").strip() or _subject(text),
                           body=text.strip(), type=kind, source="widget", user=user, context=context,
                           attachments=attachments)
    return json.dumps({"_id": ticket["_id"], "ref": ticket["ref"], "status": ticket["status"]}), 201
