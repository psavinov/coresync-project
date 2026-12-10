"""Matching job (I-06.08, plans/06 §6.2 "When"): everyone's top-50 "People like you", kept fresh.

When a list is recomputed
* **opt-in**: turning `discoverable` on marks the derived signals due (I-05.20); their recompute marks matching due
  *now* for someone without a list yet;
* **profile/value changes**: the same recompute marks matching due in DEBOUNCE (10 min; kept if already set, so a
  burst of edits is one run). `jobs/matching.recompute_due_matches` runs every minute;
* **nightly** (`recompute_active_matches`, 03:40): every discoverable user active in the last ACTIVE_DAYS, so scores
  follow activity and streaks. Large runs are split into chunks for parallel workers; each chunk shares a
  `BatchCache` (facts, profiles, an in-memory candidate index) so 100k users fit in minutes (I-06.25).

What a run does for user U (`recompute_for`)
1. candidates: discoverable people sharing ≥ 2 of U's top-5 values (`social.candidates`, ≤ 2,000);
2. hard filters from `social.rules` (one bulk load), then `social.scoring.score`;
3. U's rows are replaced by the top TOP_N with aliases unique within U's list;
4. **others' rows**: each existing row "X sees U" is rescored or dropped, and each of U's top candidates X who may
   see U gets a row for U when it beats X's weakest (X's list is trimmed back to TOP_N).

Purges are synchronous (`purge_user`, `purge_pair`): opt-out, consent withdrawal, suspension, deletion, block,
contact removal and reports all remove the rows at once, both directions, and the rules keep them out afterwards.
"""
import datetime as dt
import logging

from pymongo import DeleteMany, InsertOne, UpdateMany
from pymongo.errors import BulkWriteError

from metrics import count
from social import MATCH_CANDIDATES
from social.aliases import alias_key
from social.candidates import CandidateIndex, candidate_ids
from social.models import MatchCandidate, Shared
from social.rules import PairFacts, load_pairs, load_users, see_decision
from social.scoring import MatchProfile, score, score_total
from util.time_util import utcnow

log = logging.getLogger(__name__)
TOP_N = 50
DEBOUNCE = dt.timedelta(minutes=10)
ACTIVE_DAYS = 30
PROFILES = "profiles"


# --- purges --------------------------------------------------------------------------------------------------------

def purge_user(db, user_id):
    return db[MATCH_CANDIDATES].delete_many({"$or": [{"user_id": user_id}, {"candidate_id": user_id}]}).deleted_count


def purge_pair(db, a, b):
    return db[MATCH_CANDIDATES].delete_many({"$or": [{"user_id": a, "candidate_id": b},
                                                     {"user_id": b, "candidate_id": a}]}).deleted_count


# --- scheduling ----------------------------------------------------------------------------------------------------

def mark_due(db, user_id, now=None):
    """Debounced: a list exists → in 10 min (kept if already due); none yet (just opted in) → now."""
    now = now or utcnow()
    has_list = db[MATCH_CANDIDATES].count_documents({"user_id": user_id}, limit=1) > 0
    query = {"_id": user_id, "social.discoverable": True}
    if has_list:
        db[PROFILES].update_one({**query, "matching_due_at": None}, {"$set": {"matching_due_at": now + DEBOUNCE}})
    else:
        db[PROFILES].update_one(query, {"$set": {"matching_due_at": now}})


def due_user_ids(db, now=None, limit=200):
    now = now or utcnow()
    return [p["_id"] for p in db[PROFILES].find({"matching_due_at": {"$lte": now}}, {"_id": 1})
            .sort("matching_due_at", 1).limit(limit)]


def active_user_ids(db, now=None):
    now = now or utcnow()
    discoverable = [p["_id"] for p in db[PROFILES].find({"social.discoverable": True}, {"_id": 1})]
    since = now - dt.timedelta(days=ACTIVE_DAYS)
    return [u["_id"] for u in db.users.find({"_id": {"$in": discoverable}, "last_active_at": {"$gte": since}},
                                            {"_id": 1})]


# --- match profiles ------------------------------------------------------------------------------------------------

def _utc_offset_hours(user, now):
    from util.reminder_schedule import user_timezone
    offset = now.replace(tzinfo=dt.timezone.utc).astimezone(user_timezone(user)).utcoffset()
    return offset.total_seconds() / 3600 if offset is not None else None


def load_match_profiles(db, user_ids, now=None):
    """{id: MatchProfile} in a handful of queries."""
    now = now or utcnow()
    ids = list(dict.fromkeys(user_ids))
    users = {u["_id"]: u for u in db.users.find({"_id": {"$in": ids}}, {"timezone": 1, "last_active_at": 1})}
    profiles = {p["_id"]: p for p in db[PROFILES].find({"_id": {"$in": ids}}, {
        "intents": 1, "country": 1, "city_id": 1, "life_stage": 1, "derived.streak_days": 1})}
    values = list(db["values"].find({"user_id": {"$in": ids}, "archived_at": None},
                                    {"user_id": 1, "template_key": 1, "weight": 1}))
    categories = {t["_id"]: t.get("category") for t in db.value_templates.find(
        {"_id": {"$in": list({v["template_key"] for v in values if v.get("template_key")})}}, {"category": 1})}
    vectors, value_category = {uid: {} for uid in ids}, {}
    for v in values:
        key = v.get("template_key")
        value_category[v["_id"]] = categories.get(key)
        if key:
            vectors[v["user_id"]][key] = vectors[v["user_id"]].get(key, 0) + max(float(v.get("weight") or 0), 0.1)
    goals = {uid: set() for uid in ids}
    for g in db.goals.find({"user_id": {"$in": ids}, "archived_at": None}, {"user_id": 1, "template_id": 1, "value_id": 1}):
        if g.get("template_id"):
            goals[g["user_id"]].add(g["template_id"])
        if value_category.get(g.get("value_id")):
            goals[g["user_id"]].add(f"cat:{value_category[g['value_id']]}")
    out = {}
    for uid in ids:
        user, profile = users.get(uid) or {}, profiles.get(uid) or {}
        last = user.get("last_active_at")
        out[uid] = MatchProfile(
            values=vectors[uid], goals=goals[uid], intents=set(profile.get("intents") or ()),
            country=profile.get("country"), city_id=profile.get("city_id"),
            utc_offset_hours=_utc_offset_hours(user, now), life_stage=profile.get("life_stage"),
            days_inactive=(now - last).total_seconds() / 86400 if last else None,
            streak_days=int(((profile.get("derived") or {}).get("streak_days")) or 0))
    return out


# --- batch cache ---------------------------------------------------------------------------------------------------

class BatchCache:
    """User facts and match profiles shared by the recomputes of one job run (I-06.25).

    Each recompute needs the facts and profiles of up to ~2,000 candidates; without a cache a nightly run over 100k
    users loads the same people over and over. Within one run (minutes) the facts are fresh enough; pair facts
    (blocks, contacts, cooldowns …) are still loaded per user, and purges stay synchronous. The cache is dropped
    when it grows past MAX entries, so memory stays bounded.
    """
    MAX = 300_000

    def __init__(self, now=None, members=None):
        """`members`: the ids this run recomputes (a set, or a callable returning one, evaluated on first use)."""
        self.now = now or utcnow()
        self.facts, self.profiles = {}, {}
        self._index = None
        self._members = members

    def in_run(self, db, user_id):
        if callable(self._members):
            self._members = set(self._members())
        return bool(self._members) and user_id in self._members

    def candidate_ids(self, db, user_id):
        if self._index is None:
            self._index = CandidateIndex(db)
        return self._index.candidate_ids(db, user_id)

    def _fill(self, store, ids, loader, db):
        ids = list(dict.fromkeys(ids))
        missing = [i for i in ids if i not in store]
        if missing:
            if len(store) + len(missing) > self.MAX:
                store.clear()
                missing = ids
            store.update(loader(db, missing, self.now))
        return {i: store[i] for i in ids}

    def users(self, db, ids):
        return self._fill(self.facts, ids, load_users, db)

    def match_profiles(self, db, ids):
        return self._fill(self.profiles, ids, load_match_profiles, db)


# --- recompute -----------------------------------------------------------------------------------------------------

def _tolerate_duplicates(write):
    """Parallel chunks of a nightly run (jobs/matching) may write the same pair at once; the unique `pair` index
    keeps one row, and the rest of the batch still applies. Any other error is raised."""
    try:
        write()
    except BulkWriteError as exc:
        details = exc.details or {}
        if details.get("writeConcernErrors") or any(e.get("code") != 11000 for e in details.get("writeErrors", [])):
            raise


def _row(viewer, candidate, result, alias, now):
    shared = result["shared"]
    return MatchCandidate(user_id=viewer, candidate_id=candidate, score=result["score"],
                          shared=Shared(values=shared["values"][:10], goal_categories=shared["goal_categories"][:10],
                                        intents=shared["intents"][:6]),
                          alias=alias, computed_at=now, algo_version=result["algo_version"]).to_bson()


def recompute_for(db, user_id, now=None, cache=None):
    """Recompute `user_id`'s list and the rows that show them to others. Returns the size of their list.
    `cache`: a BatchCache shared by a job run (its `now` wins)."""
    now = cache.now if cache else (now or utcnow())
    db[PROFILES].update_one({"_id": user_id}, {"$set": {"matched_at": now}, "$unset": {"matching_due_at": ""}})
    me = load_users(db, [user_id], now)[user_id]
    if not (me.eligible and me.discoverable):
        purge_user(db, user_id)
        return 0
    found = [cid for cid, _ in (cache.candidate_ids(db, user_id) if cache else candidate_ids(db, user_id))]
    watchers = [r["user_id"] for r in db[MATCH_CANDIDATES].find({"candidate_id": user_id}, {"user_id": 1})]
    everyone = list(dict.fromkeys(found + watchers))
    if cache:
        facts = {**cache.users(db, everyone), user_id: me}
        profiles = cache.match_profiles(db, [user_id] + everyone)
        mine = profiles[user_id]
        open_pair = PairFacts()
        ranked = sorted(((score_total(mine, profiles[cid]), cid) for cid in found
                         if see_decision(me, facts[cid], open_pair)), key=lambda item: (-item[0], item[1]))
        # Cached facts may be minutes old, and pair facts (blocks, contacts, cooldowns …) aren't cached at all: walk
        # down the ranking checking live facts and pairs until TOP_N pass, so nothing blocked, suspended or opted
        # out during the run is written. Usually one round of 2 × TOP_N.
        kept, pairs, at = [], {}, 0
        while len(kept) < TOP_N and at < len(ranked):
            chunk = ranked[at:at + TOP_N * 2]
            at += len(chunk)
            ids = [cid for _, cid in chunk]
            live = load_users(db, ids, now)
            facts.update(live)
            cache.facts.update(live)
            pairs.update(load_pairs(db, user_id, ids, now))
            kept += [(t, cid) for t, cid in chunk if see_decision(me, live[cid], pairs[cid])]
        ranked = kept
        # People recomputed in this same run rank me themselves: step 4 is only for the others (e.g. inactive users).
        watchers = [w for w in watchers if not cache.in_run(db, w)]
        missing = [w for w in watchers if w not in pairs]
        if missing:
            pairs.update(load_pairs(db, user_id, missing, now))
        in_run = cache.in_run
    else:
        facts = load_users(db, [user_id] + everyone, now)
        profiles = load_match_profiles(db, [user_id] + everyone, now)
        pairs = load_pairs(db, user_id, everyone, now)
        mine = profiles[user_id]
        ranked = sorted(((score_total(mine, profiles[cid]), cid) for cid in found
                         if see_decision(me, facts[cid], pairs[cid])), key=lambda item: (-item[0], item[1]))
        in_run = None

    # 1-3: my list
    top, taken = [], set()
    for _, cid in ranked[:TOP_N]:
        result = score(mine, profiles[cid])
        alias = alias_key(user_id, cid, taken)
        taken.add(alias)
        top.append(_row(user_id, cid, result, alias, now))
    db[MATCH_CANDIDATES].delete_many({"user_id": user_id})
    if top:
        _tolerate_duplicates(lambda: db[MATCH_CANDIDATES].insert_many(top, ordered=False))

    # 4: how others see me, in one bulk write (UpdateMany on the unique pair: mongomock lacks the new UpdateOne)
    ops = []
    for other in watchers:
        if other not in facts or not see_decision(facts[other], me, pairs[other]):
            ops.append(DeleteMany({"$or": [{"user_id": user_id, "candidate_id": other},
                                           {"user_id": other, "candidate_id": user_id}]}))
            continue
        result = score(profiles[other], profiles[user_id])
        ops.append(UpdateMany({"user_id": other, "candidate_id": user_id}, {"$set": {
            "score": result["score"], "algo_version": result["algo_version"], "computed_at": now,
            "shared": Shared(**{k: result["shared"][k][:n] for k, n in
                                (("values", 10), ("goal_categories", 10), ("intents", 6))}).to_bson()}}))
    watching = set(watchers)
    newcomers = [row["candidate_id"] for row in top if row["candidate_id"] not in watching
                 and not (in_run and in_run(db, row["candidate_id"]))
                 and see_decision(facts[row["candidate_id"]], me, pairs[row["candidate_id"]])]
    lists = {other: [] for other in newcomers}
    if newcomers:
        for r in db[MATCH_CANDIDATES].find({"user_id": {"$in": newcomers}}, {"user_id": 1, "score": 1, "alias": 1}):
            lists[r["user_id"]].append(r)
    for other in newcomers:
        result = score(profiles[other], profiles[user_id])
        theirs = sorted(lists[other], key=lambda r: r["score"], reverse=True)
        if len(theirs) >= TOP_N and result["score"] <= theirs[TOP_N - 1]["score"]:
            continue
        alias = alias_key(other, user_id, {r.get("alias") for r in theirs})
        ops.append(InsertOne(_row(other, user_id, result, alias, now)))
        if len(theirs) >= TOP_N:
            weakest = sorted(theirs, key=lambda r: r["score"])[: len(theirs) + 1 - TOP_N]
            ops.append(DeleteMany({"_id": {"$in": [r["_id"] for r in weakest]}}))
    if ops:
        _tolerate_duplicates(lambda: db[MATCH_CANDIDATES].bulk_write(ops, ordered=False))
    count("social_actions_total", action="match_computed")              # OB-11
    return len(top)
