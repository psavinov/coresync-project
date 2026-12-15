"""Chat v1, REST + polling (I-06.16, plans/06 §6.4).

    GET  /social/conversations                         open conversations, newest first, with unread counts.
                                                       Sends an ETag; `If-None-Match` → 304, so the 60 s badge poll
                                                       is cheap.
    GET  /social/conversations/<id>/messages?before=   older history, newest first (30 per page, `next_before`)
    GET  /social/conversations/<id>/messages?after=    new messages since a message id, oldest first (the 5 s poll
                                                       of an open chat; also ETag / 304)
    POST /social/conversations/<id>/messages {body, confirm?}   send (≤ 2000 characters)
    POST /social/conversations/<id>/read                mark everything from the other person read
    GET  /social/badge                                 {invites, messages, total}: pending received invites and
                                                       unread messages, for the header badge (I-06.17; ETag / 304,
                                                       polled every 60 s)

Message ids are ULIDs, so they sort by time and serve as cursors. A message is `{id, mine, body, created_at,
read}`: `read` (for your own) says the other person has read it. Bodies are plain text, returned as typed; clients
must not turn links into anchors. At rest the body and the conversation preview are encrypted (I-13.19,
`util.field_crypto`): the database holds only `body_enc` / `last_message_preview_enc` ciphertext.

Who may do what: a participant of an **open** conversation reads and marks read; anyone else, and everyone once the
contact was removed or blocked (the conversation is `closed`, history hidden), gets 404, so a block can't be told
apart from a removal. Sending also needs `social.rules.can_message` (active contact, not blocked, sender not
suspended → 403 SOCIAL_SUSPENDED), the `social.chat` plan feature (every plan since the beta, per the RBAC matrix; without it a user can
still read and mark read), at most 20 messages a minute, and the content filter: slurs → 422
CONTENT_BLOCKED; in the sender's first 3 messages of a conversation, links / emails / phone numbers → 422
CONTENT_WARNING with `findings` unless the client resends with `confirm: true`; the same text to 5 people in a day
→ 422 CONTENT_BLOCKED SPAM.

The recipient gets one `message.received` inbox notice (I-06.17) when a conversation goes from nothing unread to
something unread, not one per message: the inbox, push and the e-mail digest then say "X sent you a message" once
until they read it.

Live delivery (I-06.26, plans/06 §6.5 v2): after a send, both participants' SSE streams get a `chat.message`
control event `{conversation_id, id}`, and after a read the other person gets `chat.read` `{conversation_id}`. The
events carry no message text: an open chat answers them by fetching `?after=` at once, so REST stays the source of
truth and polling remains the fallback. Redis pub/sub (I-08.07) carries them across API processes.
"""
import hashlib
import json
import logging
import re
from typing import Annotated

from flask import Blueprint, g, request
from pydantic import BaseModel, ConfigDict, StringConstraints

from db.connection import get_db
from metrics import count
from decorator.returns_json import returns_json
from decorator.token_required import token_required
from rbac.decorators import Denied, require_enabled
from notifications.service import notify, publish_control
from social import CONVERSATIONS, INVITES, MESSAGES
from social.content_filter import FIRST_MESSAGES, check_text, record_sent, spam_check
from social.models import MESSAGE_MAX, Message
from social.rules import can_message
from storage.avatars import profile_avatar_url
from util.field_crypto import chat_keyring, conversation_preview, message_aad, message_body, preview_aad
from util.http import error, json_body
from util.rate_limit import rate_limit
from util.time_util import iso_utc, utcnow
from util.ulid import new_ulid
from social.rollout import social_rollout

bp = Blueprint("social_chat", __name__)
log = logging.getLogger(__name__)
PAGE = 30
PREVIEW = 120
CURSOR = r"^[0-9A-HJKMNP-TV-Z]{26}$"


class MessageIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    body: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=MESSAGE_MAX)]
    confirm: bool = False


def unread_messages(db, me):
    """Unread messages from the other person across `me`'s open conversations."""
    open_ids = [c["_id"] for c in db[CONVERSATIONS].find({"participants": me, "closed": {"$ne": True}}, {"_id": 1})]
    if not open_ids:
        return 0
    return db[MESSAGES].count_documents({"conversation_id": {"$in": open_ids}, "sender": {"$ne": me},
                                         f"read_by.{me}": {"$exists": False}, "deleted_at": None})


def _open_conversation(db, conversation_id, me):
    return db[CONVERSATIONS].find_one({"_id": conversation_id[:64], "participants": me, "closed": {"$ne": True}})


def _other(conversation, me):
    return next(u for u in conversation["participants"] if u != me)


def _message_out(doc, me, other, ring=None):
    out = {"id": doc["_id"], "mine": doc["sender"] == me, "body": message_body(doc, ring),
           "created_at": iso_utc(doc["created_at"])}
    if out["mine"]:
        out["read"] = other in (doc.get("read_by") or {})
    return out


def _with_etag(payload):
    """(body, status, headers): 304 with no body when the client already has this exact payload."""
    body = json.dumps(payload)
    tag = '"' + hashlib.sha256(body.encode()).hexdigest()[:32] + '"'
    if tag in request.headers.get("If-None-Match", ""):
        return "", 304, {"ETag": tag}
    return body, 200, {"ETag": tag, "Cache-Control": "private, no-cache"}


@bp.route("/social/conversations", methods=["GET"])
@returns_json
@token_required
@social_rollout
def list_conversations():
    db, me = get_db(), g.current_user["_id"]
    conversations = list(db[CONVERSATIONS].find({"participants": me, "closed": {"$ne": True}}))
    others = {c["_id"]: _other(c, me) for c in conversations}
    profiles = {p["_id"]: p for p in db.profiles.find({"_id": {"$in": list(others.values())}},
                                                      {"display_name": 1, "handle": 1, "avatar_key": 1})}
    unread = {row["_id"]: row["n"] for row in db[MESSAGES].aggregate([
        {"$match": {"conversation_id": {"$in": list(others)}, "sender": {"$ne": me}, f"read_by.{me}": {"$exists": False},
                    "deleted_at": None}},
        {"$group": {"_id": "$conversation_id", "n": {"$sum": 1}}}])}
    items, ring = [], chat_keyring()
    for c in conversations:
        profile = profiles.get(others[c["_id"]])
        if profile is None:
            continue
        items.append({"id": c["_id"], "contact_id": c["contact_id"],
                      "person": {**{k: profile.get(k) for k in ("display_name", "handle")},
                                 "avatar_url": profile_avatar_url(profile)},
                      "last_message_at": iso_utc(c["last_message_at"]) if c.get("last_message_at") else None,
                      "last_message_preview": conversation_preview(c, ring), "unread": unread.get(c["_id"], 0)})
    items.sort(key=lambda i: i["last_message_at"] or "", reverse=True)
    return _with_etag({"items": items, "unread_total": sum(i["unread"] for i in items)})


@bp.route("/social/conversations/<conversation_id>/messages", methods=["GET"])
@returns_json
@token_required
@social_rollout
def list_messages(conversation_id):
    db, me = get_db(), g.current_user["_id"]
    conversation = _open_conversation(db, conversation_id, me)
    if conversation is None:
        return error(404, "Conversation not found.", code="NOT_FOUND")
    other = _other(conversation, me)
    query, ring = {"conversation_id": conversation["_id"], "deleted_at": None}, chat_keyring()
    before, after = request.args.get("before"), request.args.get("after")
    for name, value in (("before", before), ("after", after)):
        if value is not None and not re.match(CURSOR, value):
            return error(400, "Invalid cursor.", code="VALIDATION_ERROR", fields=[{"field": name, "rule": "format"}])
    if after:
        query["_id"] = {"$gt": after}
        docs = list(db[MESSAGES].find(query).sort("_id", 1).limit(PAGE * 4))
        return _with_etag({"items": [_message_out(d, me, other, ring) for d in docs]})
    if before:
        query["_id"] = {"$lt": before}
    docs = list(db[MESSAGES].find(query).sort("_id", -1).limit(PAGE + 1))
    more = len(docs) > PAGE
    docs = docs[:PAGE]
    return json.dumps({"items": [_message_out(d, me, other, ring) for d in docs],
                       "next_before": docs[-1]["_id"] if more else None})


@bp.route("/social/conversations/<conversation_id>/messages", methods=["POST"])
@rate_limit(20, 60, "social_message")
@returns_json
@token_required
@social_rollout
def send_message(conversation_id):
    body = MessageIn(**json_body())
    db, me = get_db(), g.current_user["_id"]
    conversation = _open_conversation(db, conversation_id, me)
    if conversation is None:
        return error(404, "Conversation not found.", code="NOT_FOUND")
    other = _other(conversation, me)
    decision = can_message(db, me, other)
    if decision.reason == "SOCIAL_SUSPENDED":
        return error(403, "Community features are suspended for your account.", code="SOCIAL_SUSPENDED")
    if not decision:
        return error(404, "Conversation not found.", code="NOT_FOUND")
    try:
        require_enabled("social.chat")
    except Denied as exc:
        return exc.response
    sent_before = db[MESSAGES].count_documents({"conversation_id": conversation["_id"], "sender": me},
                                               limit=FIRST_MESSAGES)
    verdict = check_text(body.body, kind="message", first_messages=sent_before < FIRST_MESSAGES)
    if not verdict.blocked:
        spam = spam_check(db, me, body.body, other)
        verdict = spam if spam.blocked else verdict
    if verdict.blocked:
        count("social_actions_total", action="content_filtered")       # OB-11
        return error(422, "This message can't be sent.", code="CONTENT_BLOCKED", findings=list(verdict.reasons),
                     fields=[{"field": "body", "rule": "content"}])
    if verdict.action == "warn" and not body.confirm:
        return error(422, "Check before sending: this shares contact details.", code="CONTENT_WARNING",
                     findings=list(verdict.reasons))
    now = utcnow()
    had_unread = db[MESSAGES].count_documents({"conversation_id": conversation["_id"], "sender": me,
                                               f"read_by.{other}": {"$exists": False}, "deleted_at": None}, limit=1)
    ring, message_id = chat_keyring(), new_ulid()
    doc = Message(_id=message_id, conversation_id=conversation["_id"], sender=me, created_at=now, read_by={me: now},
                  body_enc=ring.encrypt(body.body, message_aad(message_id))).to_bson()
    db[MESSAGES].insert_one(doc)
    db[CONVERSATIONS].update_one({"_id": conversation["_id"]}, {
        "$set": {"last_message_at": now,
                 "last_message_preview_enc": ring.encrypt(body.body[:PREVIEW], preview_aad(conversation["_id"]))},
        "$unset": {"last_message_preview": ""}})
    record_sent(db, me, body.body, other, now)
    count("social_actions_total", action="message_sent")                # OB-11
    if not had_unread:
        _notify_message(db, me, other, conversation["_id"], doc["_id"])
    for user in (other, me):                                  # me: my other tabs and devices
        publish_control(user, "chat.message", {"conversation_id": conversation["_id"], "id": doc["_id"]})
    return json.dumps(_message_out(doc, me, other, ring)), 201


def _notify_message(db, sender, recipient, conversation_id, message_id):
    """Names the sender: they are a contact, so their name is already revealed. Never breaks the send."""
    try:
        profile = db.profiles.find_one({"_id": sender}, {"display_name": 1, "handle": 1}) or {}
        notify(recipient, "message.received", "MESSAGE_RECEIVED",
               {"name": profile.get("display_name") or profile.get("handle") or ""},
               data={"conversation_id": conversation_id}, dedupe_key=f"message:{message_id}", db=db)
    except Exception:
        log.exception("message.received notification failed")


@bp.route("/social/badge", methods=["GET"])
@returns_json
@token_required
@social_rollout
def badge():
    db, me = get_db(), g.current_user["_id"]
    invites = db[INVITES].count_documents({"to_user": me, "status": "pending", "expires_at": {"$gt": utcnow()}})
    messages = unread_messages(db, me)
    return _with_etag({"invites": invites, "messages": messages, "total": invites + messages})


@bp.route("/social/conversations/<conversation_id>/read", methods=["POST"])
@returns_json
@token_required
@social_rollout
def mark_read(conversation_id):
    db, me = get_db(), g.current_user["_id"]
    conversation = _open_conversation(db, conversation_id, me)
    if conversation is None:
        return error(404, "Conversation not found.", code="NOT_FOUND")
    done = db[MESSAGES].update_many({"conversation_id": conversation["_id"], "sender": {"$ne": me},
                                     f"read_by.{me}": {"$exists": False}}, {"$set": {f"read_by.{me}": utcnow()}})
    if done.modified_count:
        publish_control(_other(conversation, me), "chat.read", {"conversation_id": conversation["_id"]})
    return "", 204
