"""Block and unblock (I-06.15, plans/06 §6.1 #8, §6.6 "Block guarantees").

`block(db, blocker, blocked)`, in this order, so a failure part-way still leaves the pair apart:
1. the `blocks` row (unique per direction; blocking twice is a no-op);
2. match candidates purged both ways (`social.matching.purge_pair`);
3. pending invites either way → status `blocked`;
4. an active contact is closed (`active: false`, removed_by the blocker) and its conversation `closed`.
From then on `social.rules` answers BLOCKED to every see / invite / message check, both directions, and the job
never brings the pair back. The blocked person is **not told**: no notification, and every endpoint answers them
like for an unknown person.

`unblock(db, blocker, block_id)` deletes the row and starts a 90-day cooldown (`unblocked`), so the pair isn't
suggested again straight away. A closed contact is not restored.
"""
import uuid

from social import BLOCKS, CONTACTS, CONVERSATIONS, COOLDOWNS, INVITES, pair_key
from social.matching import purge_pair
from social.models import Block, Cooldown
from util.time_util import utcnow


def block(db, blocker, blocked, now=None):
    """Returns (block document, created?)."""
    now = now or utcnow()
    existing = db[BLOCKS].find_one({"blocker": blocker, "blocked": blocked})
    if existing is None:
        doc = Block(_id=uuid.uuid4().hex, blocker=blocker, blocked=blocked, created_at=now).to_bson()
        db[BLOCKS].update_one({"blocker": blocker, "blocked": blocked}, {"$setOnInsert": doc}, upsert=True)
    key = pair_key(blocker, blocked)
    purge_pair(db, blocker, blocked)
    db[INVITES].update_many({"pair_key": key, "status": "pending"},
                            {"$set": {"status": "blocked", "responded_at": now}})
    contacts = [c["_id"] for c in db[CONTACTS].find({"pair_key": key, "active": True}, {"_id": 1})]
    if contacts:
        db[CONTACTS].update_many({"_id": {"$in": contacts}}, {"$set": {
            "active": False, "removed_at": now, "removed_by": blocker}})
        db[CONVERSATIONS].update_many({"contact_id": {"$in": contacts}}, {"$set": {"closed": True}})
    return db[BLOCKS].find_one({"blocker": blocker, "blocked": blocked}), existing is None


def unblock(db, blocker, block_id, now=None):
    """True when the blocker's row existed and is gone (a 90-day cooldown starts)."""
    now = now or utcnow()
    row = db[BLOCKS].find_one({"_id": block_id, "blocker": blocker})
    if row is None:
        return False
    db[BLOCKS].delete_one({"_id": block_id})
    cooldown = Cooldown(users=[blocker, row["blocked"]], cause="unblocked", created_at=now).to_bson()
    db[COOLDOWNS].update_one({"pair_key": cooldown["pair_key"]}, {"$set": cooldown}, upsert=True)
    return True


def was_contact(db, a, b):
    return db[CONTACTS].count_documents({"pair_key": pair_key(a, b)}, limit=1) > 0


def blocks_of(db, blocker):
    return list(db[BLOCKS].find({"blocker": blocker}).sort("created_at", -1))


