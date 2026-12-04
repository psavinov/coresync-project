"""Candidate generation through an inverted index (I-06.05, plans/06 §6.2 "Computation & scale").

The index is MongoDB's own: a partial multikey index on `profiles.derived.top_values` that holds only discoverable
profiles (`value_index`, migration 0045). Each entry is one `value_key → profile`, which is exactly
`value_key → [discoverable user ids]`, and the database keeps it consistent by itself:

* opt-out (switch off, or matching consent withdrawn → `discoverable: false`) drops the profile from the index in
  the same write;
* value changes update `derived.top_values` through the derived-signals job (I-05.20); turning `discoverable` on
  marks the profile for a recompute too, so a new member's values are fresh within the debounce window;
* account deletion removes the profile.

`candidate_ids(db, user_id)` = discoverable people sharing ≥ MIN_SHARED of the user's top-5 values, most shared
first, capped at CAP. Hard filters (blocks, cooldowns, languages, eligibility…) are applied afterwards by
`social.rules`; scoring by `social.scoring`.
"""
COLLECTION = "profiles"
MIN_SHARED = 2
CAP = 2000
TOP = 5


def top_values_of(db, user_id):
    profile = db[COLLECTION].find_one({"_id": user_id}, {"derived.top_values": 1}) or {}
    return list(((profile.get("derived") or {}).get("top_values") or [])[:TOP])


def candidate_ids(db, user_id, top_values=None, min_shared=MIN_SHARED, cap=CAP):
    """[(candidate_id, shared count)] for `user_id`, most shared first (ties by id for stable paging)."""
    keys = list(top_values if top_values is not None else top_values_of(db, user_id))[:TOP]
    if len(keys) < min_shared:
        return []
    rows = db[COLLECTION].aggregate([
        {"$match": {"social.discoverable": True, "derived.top_values": {"$in": keys}, "_id": {"$ne": user_id}}},
        {"$project": {"derived.top_values": 1}},
        {"$unwind": "$derived.top_values"},
        {"$match": {"derived.top_values": {"$in": keys}}},
        {"$group": {"_id": "$_id", "shared": {"$sum": 1}}},
        {"$match": {"shared": {"$gte": min_shared}}},
        {"$sort": {"shared": -1, "_id": 1}},
        {"$limit": cap},
    ])
    return [(row["_id"], row["shared"]) for row in rows]
