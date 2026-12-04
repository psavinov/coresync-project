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


class CandidateIndex:
    """The same answer as `candidate_ids`, from memory, for a batch run (I-06.25).

    The aggregation costs ~0.4 s per user on 100k profiles (popular values match a large share of everyone), which
    alone would take hours for a nightly run. This loads every discoverable profile's top values once and keeps one
    bitset (a Python int) per value key, bit i = the i-th profile by id; a lookup adds the user's ≤ 5 bitsets with
    bitwise full adders and reads the "shared = 5, 4, 3, 2" sets in id order. Built once per run (~1 s per 100k), so
    people who opt in during the run join the next one.
    """

    def __init__(self, db):
        rows = sorted(db[COLLECTION].find({"social.discoverable": True}, {"derived.top_values": 1}),
                      key=lambda r: r["_id"])
        self.ids = [r["_id"] for r in rows]
        self.position = {uid: i for i, uid in enumerate(self.ids)}
        bits = {}
        for i, row in enumerate(rows):
            for key in set((row.get("derived") or {}).get("top_values") or ()):
                bits.setdefault(key, []).append(i)
        self.masks = {key: self._mask(positions, len(rows)) for key, positions in bits.items()}
        self.top = {r["_id"]: list(((r.get("derived") or {}).get("top_values") or [])[:TOP]) for r in rows}

    @staticmethod
    def _mask(positions, size):
        raw = bytearray((size + 7) // 8)
        for i in positions:
            raw[i >> 3] |= 1 << (i & 7)
        return int.from_bytes(raw, "little")

    def candidate_ids(self, db, user_id, min_shared=MIN_SHARED, cap=CAP):
        keys = self.top[user_id] if user_id in self.top else top_values_of(db, user_id)
        keys = list(dict.fromkeys(keys))[:TOP]
        if len(keys) < min_shared:
            return []
        s0 = s1 = s2 = 0                       # the per-person count of shared keys, as three bit planes
        for key in keys:
            m = self.masks.get(key, 0)
            carry0 = s0 & m
            s0 ^= m
            carry1 = s1 & carry0
            s1 ^= carry0
            s2 |= carry1
        if user_id in self.position:
            me = ~(1 << self.position[user_id])
            s0, s1, s2 = s0 & me, s1 & me, s2 & me
        levels = [(5, s2 & s0), (4, s2 & ~s0), (3, s1 & s0 & ~s2), (2, s1 & ~s0 & ~s2)]
        out = []
        for shared, mask in levels:
            if shared < min_shared or not mask:
                continue
            text = format(mask, "b")[::-1]         # character i = bit i
            at = text.find("1")
            while at != -1:
                out.append((self.ids[at], shared))
                if len(out) >= cap:
                    return out
                at = text.find("1", at + 1)
        return out
