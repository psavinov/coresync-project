"""Message retention (I-06.24, plans/06 §6.3 "Retention").

Messages are kept while the contact is active. When a contact is removed or blocked its conversation is closed and
hidden from both people at once (I-06.14, I-06.15); `purge_closed_conversations` deletes the messages
`RETENTION_DAYS` (90) after the contact ended, and clears the conversation's preview. A conversation is **held** while
an abuse report between the two people is still open or under review (moderators need the evidence); it is purged
on the first run after the report is closed. The conversation and contact documents stay (with `purged_at`), so
the cooldown and "was a contact" rules keep working; account deletion still removes everything (`social.erasure`).

Runs daily (`jobs.matching.purge_social_messages`, 04:30 UTC). The data export (`social_export`) reads live data
only, so a purged message can't reappear in a download.
"""
import datetime as dt

from social import ABUSE_REPORTS, CONTACTS, CONVERSATIONS, MESSAGES
from util.field_crypto import chat_keyring, message_body
from util.time_util import utcnow

RETENTION_DAYS = 90
HOLDING_STATUSES = ("open", "reviewing")
BATCH = 500


def held_by_report(db, a, b):
    return db[ABUSE_REPORTS].count_documents({
        "status": {"$in": list(HOLDING_STATUSES)},
        "$or": [{"reporter": a, "target_user": b}, {"reporter": b, "target_user": a}]}, limit=1) > 0


def purge_closed_conversations(db, now=None):
    """Returns {"conversations": purged, "messages": deleted, "held": skipped for an open report}."""
    now = now or utcnow()
    cutoff = now - dt.timedelta(days=RETENTION_DAYS)
    ended = {c["_id"]: c for c in db[CONTACTS].find({"active": False, "removed_at": {"$lte": cutoff}},
                                                     {"users": 1}).limit(BATCH * 4)}
    out = {"conversations": 0, "messages": 0, "held": 0}
    if not ended:
        return out
    for conversation in db[CONVERSATIONS].find({"contact_id": {"$in": list(ended)}, "purged_at": None},
                                               {"contact_id": 1, "participants": 1}).limit(BATCH):
        if held_by_report(db, *conversation["participants"]):
            out["held"] += 1
            continue
        out["messages"] += db[MESSAGES].delete_many({"conversation_id": conversation["_id"]}).deleted_count
        db[CONVERSATIONS].update_one({"_id": conversation["_id"]}, {
            "$set": {"purged_at": now, "closed": True}, "$unset": {"last_message_preview": "", "last_message_preview_enc": ""}})
        out["conversations"] += 1
    return out


def social_export(db, user_id):
    """The user's own social data for the data export (I-05.10): {file name: [documents]}.

    Other people appear by handle only where they were revealed (an accepted contact), never by raw id; messages are
    the ones the user wrote (the other person's words are theirs), in conversations not yet purged.
    """
    contacts = list(db[CONTACTS].find({"users": user_id}).sort("created_at", 1))
    others = {c["_id"]: next(u for u in c["users"] if u != user_id) for c in contacts}
    handles = {p["_id"]: p.get("handle") for p in db.profiles.find({"_id": {"$in": list(others.values())}},
                                                                   {"handle": 1})}
    out_contacts = [{"id": c["_id"], "with_handle": handles.get(others[c["_id"]]), "active": c.get("active", False),
                     "created_at": c.get("created_at"), "removed_at": c.get("removed_at")} for c in contacts]
    ring = chat_keyring()
    out_messages = [{"id": m["_id"], "conversation_id": m["conversation_id"], "body": message_body(m, ring),
                     "created_at": m["created_at"], "edited_at": m.get("edited_at")}
                    for m in db[MESSAGES].find({"sender": user_id, "deleted_at": None}).sort("_id", 1)]
    out_invites = [{"id": i["_id"], "status": i["status"], "preset_id": i.get("preset_id"), "message": i.get("message"),
                    "created_at": i["created_at"], "responded_at": i.get("responded_at")}
                   for i in db["invites"].find({"from_user": user_id}).sort("created_at", 1)]
    return {"social_contacts": out_contacts, "social_messages_sent": out_messages, "social_invites_sent": out_invites}
