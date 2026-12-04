"""Matching job (I-06.08, plans/06 §6.2 "When"): everyone's top-50 "People like you", kept fresh.

When a list is recomputed
* **opt-in**: turning `discoverable` on marks the derived signals due (I-05.20); their recompute marks matching due
  *now* for someone without a list yet;
* **profile/value changes**: the same recompute marks matching due in DEBOUNCE (10 min; kept if already set, so a
  burst of edits is one run). `jobs/matching.recompute_due_matches` runs every minute;
* **nightly** (`recompute_active_matches`, 03:40): every discoverable user active in the last ACTIVE_DAYS, so scores
  follow activity and streaks.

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

from social import MATCH_CANDIDATES
from social.aliases import alias_key
from social.candidates import candidate_ids
from social.models import MatchCandidate, Shared
from social.rules import load_pairs, load_users, see_decision
from social.scoring import MatchProfile, score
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


# --- recompute -----------------------------------------------------------------------------------------------------

def _row(viewer, candidate, result, alias, now):
    shared = result["shared"]
    return MatchCandidate(user_id=viewer, candidate_id=candidate, score=result["score"],
                          shared=Shared(values=shared["values"][:10], goal_categories=shared["goal_categories"][:10],
                                        intents=shared["intents"][:6]),
                          alias=alias, computed_at=now, algo_version=result["algo_version"]).to_bson()


def recompute_for(db, user_id, now=None):
    """Recompute `user_id`'s list and the rows that show them to others. Returns the size of their list."""
    now = now or utcnow()
    db[PROFILES].update_one({"_id": user_id}, {"$set": {"matched_at": now}, "$unset": {"matching_due_at": ""}})
    me = load_users(db, [user_id], now)[user_id]
    if not (me.eligible and me.discoverable):
        purge_user(db, user_id)
        return 0
    found = [cid for cid, _ in candidate_ids(db, user_id)]
    watchers = [r["user_id"] for r in db[MATCH_CANDIDATES].find({"candidate_id": user_id}, {"user_id": 1})]
    everyone = list(dict.fromkeys(found + watchers))
    facts = load_users(db, [user_id] + everyone, now)
    pairs = load_pairs(db, user_id, everyone, now)
    profiles = load_match_profiles(db, [user_id] + everyone, now)

    # 1-3: my list
    scored = []
    for cid in found:
        if see_decision(me, facts[cid], pairs[cid]):
            scored.append((score(profiles[user_id], profiles[cid]), cid))
    scored.sort(key=lambda item: (-item[0]["score"], item[1]))
    top, taken = [], set()
    for result, cid in scored[:TOP_N]:
        alias = alias_key(user_id, cid, taken)
        taken.add(alias)
        top.append(_row(user_id, cid, result, alias, now))
    db[MATCH_CANDIDATES].delete_many({"user_id": user_id})
    if top:
        db[MATCH_CANDIDATES].insert_many(top)

    # 4: how others see me
    for other in watchers:
        if other not in facts or not see_decision(facts[other], me, pairs[other]):
            purge_pair(db, user_id, other)
            continue
        result = score(profiles[other], profiles[user_id])
        db[MATCH_CANDIDATES].update_one({"user_id": other, "candidate_id": user_id}, {"$set": {
            "score": result["score"], "algo_version": result["algo_version"], "computed_at": now,
            "shared": Shared(**{k: result["shared"][k][:n] for k, n in
                                (("values", 10), ("goal_categories", 10), ("intents", 6))}).to_bson()}})
    for row in top:
        other = row["candidate_id"]
        if other in watchers or not see_decision(facts[other], me, pairs[other]):
            continue
        result = score(profiles[other], profiles[user_id])
        theirs = list(db[MATCH_CANDIDATES].find({"user_id": other}, {"score": 1, "alias": 1}).sort("score", -1))
        if len(theirs) >= TOP_N and result["score"] <= theirs[TOP_N - 1]["score"]:
            continue
        alias = alias_key(other, user_id, {r.get("alias") for r in theirs})
        db[MATCH_CANDIDATES].insert_one(_row(other, user_id, result, alias, now))
        if len(theirs) >= TOP_N:
            weakest = sorted(theirs, key=lambda r: r["score"])[: len(theirs) + 1 - TOP_N]
            db[MATCH_CANDIDATES].delete_many({"_id": {"$in": [r["_id"] for r in weakest]}})
    return len(top)
