"""Contacts (I-06.14, plans/06 §6.1 #7, §6.4).

    GET    /social/contacts        active contacts, newest activity first: the other person's `contact_view` (name,
                                   handle, avatar and the fields their visibility allows), the conversation and its
                                   last message, and a `user_ref` for Block / Report
    DELETE /social/contacts/<id>   remove: the contact goes for both, the chat closes for both (history hidden), a
                                   90-day `removed` cooldown starts and the pair leaves matching. Nobody is notified.

Only a participant can see or remove a contact; anyone else's id answers 404. Removing twice is 404 the second time.
Contacts are a social feature but need no plan feature beyond `social.enabled`: a user who lost Community access
can still remove someone.
"""
import json

from flask import Blueprint, g

from db.connection import get_db
from db.serializers import contact_view
from decorator.returns_json import returns_json
from decorator.token_required import token_required
from social import CONTACTS, CONVERSATIONS, refs
from social.cooldowns import start_cooldown
from social.matching import purge_pair
from util.field_crypto import chat_keyring, conversation_preview
from util.http import error
from util.rate_limit import rate_limit
from util.time_util import iso_utc, utcnow
from social.rollout import social_rollout

bp = Blueprint("social_contacts", __name__)
LIST_LIMIT = 200


def other_of(contact, me):
    return next(u for u in contact["users"] if u != me)


def remove_contact(db, contact, by, now=None):
    """Closes the contact and its conversation, starts the cooldown, purges matching rows. True if it was active."""
    now = now or utcnow()
    done = db[CONTACTS].update_one({"_id": contact["_id"], "active": True},
                                   {"$set": {"active": False, "removed_at": now, "removed_by": by}})
    if not done.modified_count:
        return False
    db[CONVERSATIONS].update_many({"contact_id": contact["_id"]}, {"$set": {"closed": True}})
    a, b = contact["users"]
    start_cooldown(db, a, b, "removed", now)
    purge_pair(db, a, b)
    return True


@bp.route("/social/contacts", methods=["GET"])
@returns_json
@token_required
@social_rollout
def list_contacts():
    db, me = get_db(), g.current_user["_id"]
    contacts = list(db[CONTACTS].find({"users": me, "active": True}).limit(LIST_LIMIT))
    others = {c["_id"]: other_of(c, me) for c in contacts}
    profiles = {p["_id"]: p for p in db.profiles.find({"_id": {"$in": list(others.values())}})}
    chats = {c["contact_id"]: c for c in db[CONVERSATIONS].find({"contact_id": {"$in": list(others)}})}
    items, ring = [], chat_keyring()
    for contact in contacts:
        profile = profiles.get(others[contact["_id"]])
        if profile is None:                                   # the account is being erased
            continue
        chat = chats.get(contact["_id"]) or {}
        items.append({
            "id": contact["_id"], "created_at": iso_utc(contact["created_at"]),
            "person": contact_view(profile), "user_ref": refs.make_ref(me, profile["_id"], kind="user"),
            "conversation_id": chat.get("_id"),
            "last_message_at": iso_utc(chat["last_message_at"]) if chat.get("last_message_at") else None,
            "last_message_preview": conversation_preview(chat, ring) if chat else None,
        })
    items.sort(key=lambda i: i["last_message_at"] or i["created_at"], reverse=True)
    return json.dumps({"items": items})


@bp.route("/social/contacts/<contact_id>", methods=["DELETE"])
@rate_limit(60, 3600, "social_contact_remove")
@returns_json
@token_required
@social_rollout
def delete_contact(contact_id):
    db, me = get_db(), g.current_user["_id"]
    contact = db[CONTACTS].find_one({"_id": contact_id[:64], "users": me, "active": True})
    if contact is None or not remove_contact(db, contact, me):
        return error(404, "Contact not found.", code="NOT_FOUND")
    return "", 204
