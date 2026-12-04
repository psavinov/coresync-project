"""Admin API for support tickets (I-14.11). Same gate as every admin endpoint (`rbac/admin.py`).

| Endpoint | |
|----------|-|
| `GET /api/v1/admin/tickets?status=&type=&assignee=&email=&user_id=&before=&limit=` | List, newest activity first, without message bodies; `next_before` pages |
| `GET /api/v1/admin/tickets/<id>` | One ticket with its messages |
| `PATCH /api/v1/admin/tickets/<id>` | `{status?, assignee?}`: assignee is a staff user id (`admin.access` or `moderation.access`) or null |
| `GET /api/v1/admin/tickets/<id>/attachments/<aid>` | A screenshot from the feedback widget (I-14.12), as a download |
| `POST /api/v1/admin/tickets/<id>/replies` | `{body}`: emails the reply (Reply-To SUPPORT_EMAIL), appends it, sets status `pending` |

Lookups are audited too, not only changes: `ticket.view` (opening a ticket), `ticket.attachment` (a screenshot), `ticket.lookup` (listing filtered by a
person: `email` or `user_id`), plus `ticket.update` / `ticket.reply`. The audit holds ids and fields, never bodies.
"""
import datetime
import json

from flask import Blueprint, Response, g, request

from db.connection import get_db
from db.model.base import new_id
from decorator.returns_json import returns_json
from rbac.admin import admin_required, record
from rbac.service import entitlements
from support.service import COLLECTION, MAX_BODY, STATUSES, TYPES, reply_message_id, send_reply
from util.http import error, json_body, not_found
from util.json_util import custom_json_util
from util.time_util import utcnow
from util.users import normalize_email

bp = Blueprint("support_admin", __name__)
PREFIX = "/api/v1/admin/tickets"
MAX_LIMIT = 100
LIST_FIELDS = {"messages": 0, "attachments.data": 0}
DETAIL_FIELDS = {"attachments.data": 0}


def _dump(payload, status=200):
    return json.dumps(payload, default=custom_json_util), status


def _summary(ticket):
    return {"status": ticket.get("status"), "assignee": ticket.get("assignee")}


@bp.route(PREFIX, methods=["GET"])
@returns_json
@admin_required()
def list_tickets():
    args = request.args
    query = {}
    for key, allowed in (("status", STATUSES), ("type", TYPES)):
        if args.get(key):
            if args[key] not in allowed:
                return error(400, f"Unknown {key}.", code="VALIDATION_ERROR", fields=[{"field": key, "rule": "enum"}])
            query[key] = args[key]
    if args.get("assignee"):
        query["assignee"] = None if args["assignee"] == "none" else args["assignee"][:64]
    person = {}
    if args.get("email"):
        person["email"] = normalize_email(args["email"])[:254]
    if args.get("user_id"):
        person["user_id"] = args["user_id"][:64]
    query.update(person)
    if args.get("before"):
        try:
            query["last_message_at"] = {"$lt": datetime.datetime.fromisoformat(args["before"])}
        except ValueError:
            return error(400, "`before` must be an ISO date-time.", code="VALIDATION_ERROR",
                         fields=[{"field": "before", "rule": "datetime"}])
    try:
        limit = max(1, min(int(args.get("limit", 50)), MAX_LIMIT))
    except ValueError:
        limit = 50
    db = get_db()
    items = list(db[COLLECTION].find(query, LIST_FIELDS).sort("last_message_at", -1).limit(limit))
    if person:
        record(db, "ticket.lookup", "user", person.get("user_id") or person["email"], None,
               {"filter": person, "results": len(items)})
    next_before = items[-1]["last_message_at"] if len(items) == limit else None
    return _dump({"items": items, "next_before": next_before})


def _load(db, ticket_id):
    return db[COLLECTION].find_one({"_id": ticket_id[:64]}, DETAIL_FIELDS)


@bp.route(f"{PREFIX}/<ticket_id>", methods=["GET"])
@returns_json
@admin_required()
def get_ticket(ticket_id):
    db = get_db()
    ticket = _load(db, ticket_id)
    if ticket is None:
        return not_found("Ticket")
    record(db, "ticket.view", "ticket", ticket["_id"], None, None)
    return _dump(ticket)


@bp.route(f"{PREFIX}/<ticket_id>/attachments/<attachment_id>", methods=["GET"])
@returns_json
@admin_required()
def get_attachment(ticket_id, attachment_id):
    db = get_db()
    ticket = db[COLLECTION].find_one({"_id": ticket_id[:64]}, {"attachments": 1})
    found = next((a for a in (ticket or {}).get("attachments") or [] if a["_id"] == attachment_id[:64]), None)
    if found is None:
        return not_found("Attachment")
    record(db, "ticket.attachment", "ticket", ticket["_id"], None, {"attachment_id": found["_id"]})
    extension = found["content_type"].split("/")[1].replace("jpeg", "jpg")
    return Response(bytes(found["data"]), mimetype=found["content_type"], headers={
        "Content-Disposition": f'attachment; filename="ticket-{ticket["_id"][:8]}-{found["_id"][:8]}.{extension}"',
        "X-Content-Type-Options": "nosniff", "Cache-Control": "no-store"})


def _is_staff(db, user_id):
    if not db.users.find_one({"_id": user_id}, {"_id": 1}):
        return False
    features = entitlements(user_id, db=db).features
    return bool(features.get("admin.access") or features.get("moderation.access"))


@bp.route(f"{PREFIX}/<ticket_id>", methods=["PATCH"])
@returns_json
@admin_required()
def update_ticket(ticket_id):
    db = get_db()
    ticket = _load(db, ticket_id)
    if ticket is None:
        return not_found("Ticket")
    body = json_body()
    unknown = sorted(set(body) - {"status", "assignee"})
    if unknown:
        return error(400, f"Unknown field(s): {', '.join(unknown)}", code="VALIDATION_ERROR",
                     fields=[{"field": f, "rule": "unknown"} for f in unknown])
    changes = {}
    if "status" in body:
        if body["status"] not in STATUSES:
            return error(400, "Unknown status.", code="VALIDATION_ERROR", fields=[{"field": "status", "rule": "enum"}])
        changes["status"] = body["status"]
    if "assignee" in body:
        assignee = body["assignee"]
        if assignee is not None and (not isinstance(assignee, str) or not _is_staff(db, assignee)):
            return error(400, "The assignee must be a staff member.", code="VALIDATION_ERROR",
                         fields=[{"field": "assignee", "rule": "staff"}])
        changes["assignee"] = assignee
    if not changes:
        return _dump(ticket)
    changes["updated_at"] = utcnow()
    db[COLLECTION].update_one({"_id": ticket["_id"]}, {"$set": changes})
    after = {**ticket, **changes}
    record(db, "ticket.update", "ticket", ticket["_id"], _summary(ticket), _summary(after))
    return _dump(after)


@bp.route(f"{PREFIX}/<ticket_id>/replies", methods=["POST"])
@returns_json
@admin_required()
def reply_to_ticket(ticket_id):
    db = get_db()
    ticket = _load(db, ticket_id)
    if ticket is None:
        return not_found("Ticket")
    text = json_body().get("body")
    if not isinstance(text, str) or not text.strip() or len(text) > MAX_BODY:
        return error(400, f"`body` is required (at most {MAX_BODY} characters).", code="VALIDATION_ERROR",
                     fields=[{"field": "body", "rule": "required"}])
    if not ticket.get("email"):
        return error(409, "This ticket has no email address to reply to.", code="TICKET_NO_EMAIL")
    now = utcnow()
    message_id = new_id()
    message = {"_id": message_id, "from": "staff", "author": g.current_user["_id"], "body": text.strip(), "at": now,
               "emailed": True, "message_id": reply_message_id(ticket["_id"], message_id)}
    status = "pending" if ticket["status"] in ("open", "pending") else ticket["status"]
    db[COLLECTION].update_one({"_id": ticket["_id"]}, {"$push": {"messages": message},
                                                       "$set": {"status": status, "updated_at": now,
                                                                "last_message_at": now}})
    owner = db.users.find_one({"_id": ticket["user_id"]}, {"language": 1}) if ticket.get("user_id") else None
    send_reply(ticket, message["body"], lang=(owner or {}).get("language"), message_id=message["message_id"])
    record(db, "ticket.reply", "ticket", ticket["_id"], _summary(ticket),
           {"status": status, "message_id": message["_id"]})
    return _dump({**ticket, "status": status, "messages": [*ticket["messages"], message]}, 201)
