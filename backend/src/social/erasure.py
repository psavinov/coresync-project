"""Erase a user's social data (I-06.01, plans/06 §6.3 "Account deletion removes all of the user's social data").

Called from `util.account_deletion.erase_user_data`. Rows that involve the user are deleted, including the other
person's view of them (their candidate rows, the shared contact, conversation and messages). Abuse reports the user
*filed* are deleted; reports *about* the user keep the reason and status for moderation statistics but lose the link
(`target_user` → None).
"""
from social import (ABUSE_REPORTS, BLOCKS, CONTACTS, CONVERSATIONS, COOLDOWNS, INVITES, MATCH_CANDIDATES,
                    MESSAGES)


def erase_social(db, user_id):
    counts = {}
    counts[MATCH_CANDIDATES] = db[MATCH_CANDIDATES].delete_many(
        {"$or": [{"user_id": user_id}, {"candidate_id": user_id}]}).deleted_count
    counts[INVITES] = db[INVITES].delete_many({"$or": [{"from_user": user_id}, {"to_user": user_id}]}).deleted_count
    conversation_ids = [c["_id"] for c in db[CONVERSATIONS].find({"participants": user_id}, {"_id": 1})]
    counts[MESSAGES] = db[MESSAGES].delete_many({"conversation_id": {"$in": conversation_ids}}).deleted_count \
        if conversation_ids else 0
    counts[CONVERSATIONS] = db[CONVERSATIONS].delete_many({"participants": user_id}).deleted_count
    counts[CONTACTS] = db[CONTACTS].delete_many({"users": user_id}).deleted_count
    counts[BLOCKS] = db[BLOCKS].delete_many({"$or": [{"blocker": user_id}, {"blocked": user_id}]}).deleted_count
    counts[COOLDOWNS] = db[COOLDOWNS].delete_many({"users": user_id}).deleted_count
    counts[ABUSE_REPORTS] = db[ABUSE_REPORTS].delete_many({"reporter": user_id}).deleted_count
    db[ABUSE_REPORTS].update_many({"target_user": user_id}, {"$set": {"target_user": None}})
    db.content_fingerprints.delete_many({"recipient": user_id})     # sent *to* them (their own: OWNED_BY_USER_ID)
    return counts
