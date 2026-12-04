"""Relationship rules (I-06.03, plans/06 §6.2 "Hard filters", §6.6 "Block guarantees"): the one place that decides
whether two people may see, invite or message each other. Matching, invites and chat must ask here.

    can_see(db, viewer, target)       target may appear in viewer's suggestions / as an anonymous card
    can_invite(db, sender, recipient) sender may send an invite (everything can_see needs, from the sender's side)
    can_message(db, sender, other)    sender may write in their chat

Each returns a `Decision(allowed, reason)`. Checks run in a fixed order and a **block always wins**: a blocked pair
(either direction) gets reason BLOCKED from every check. Callers must not tell the user *why* someone is out of
reach: answer like for an unknown person (404) so a block can't be detected.

Hard filters for see / invite (both directions unless noted):
    SELF                 the same person
    BLOCKED              a block either way
    NOT_ELIGIBLE         either side fails social.eligibility (18+, verified, ≥ 7 days, ≥ 3 values, consent,
                         not suspended)
    NOT_DISCOVERABLE     either side isn't discoverable
    ALREADY_CONTACTS     an active contact exists
    INVITE_PENDING       a pending invite either way
    COOLDOWN             a cooldown (declined / expired / removed / unblocked / dismissed) hasn't ended
    REPORTED             one has reported the other (I-06.18 auto-hide, both ways)
    NO_SHARED_LANGUAGE   no language in common
    INVITES_CLOSED       the target's `invites_from` excludes the viewer ("nobody"; "same_country" and another
                         country). Seeing and inviting share it: people who can't be invited aren't suggested.
Messaging needs only: not BLOCKED, the sender not suspended (SOCIAL_SUSPENDED), and an active contact
(NOT_CONTACTS otherwise).

The decisions are pure functions over loaded facts (`UserFacts`, `PairFacts`), so the matching job can check many
pairs from one bulk load and the property tests can run without a database.
"""
from dataclasses import dataclass, field

from social import ABUSE_REPORTS, BLOCKS, CONTACTS, COOLDOWNS, INVITES, pair_key
from social.eligibility import check as eligibility_check
from social.reports import reported_either_way
from util.time_util import utcnow


@dataclass(frozen=True)
class Decision:
    allowed: bool
    reason: str | None = None

    def __bool__(self):
        return self.allowed


ALLOWED = Decision(True)


@dataclass(frozen=True)
class UserFacts:
    id: str
    eligible: bool = False
    suspended: bool = False
    discoverable: bool = False
    languages: frozenset = field(default_factory=frozenset)
    country: str | None = None
    invites_from: str = "matches"


@dataclass(frozen=True)
class PairFacts:
    blocked: bool = False             # either direction
    contact: bool = False             # an active contact
    pending_invite: bool = False      # either direction
    cooldown: bool = False            # an unexpired cooldown
    reported: bool = False            # an abuse report either way (I-06.18: hidden from each other)


def _see(viewer, target, pair):
    if viewer.id == target.id:
        return Decision(False, "SELF")
    if pair.blocked:
        return Decision(False, "BLOCKED")
    if not (viewer.eligible and target.eligible):
        return Decision(False, "NOT_ELIGIBLE")
    if not (viewer.discoverable and target.discoverable):
        return Decision(False, "NOT_DISCOVERABLE")
    if pair.contact:
        return Decision(False, "ALREADY_CONTACTS")
    if pair.pending_invite:
        return Decision(False, "INVITE_PENDING")
    if pair.cooldown:
        return Decision(False, "COOLDOWN")
    if pair.reported:
        return Decision(False, "REPORTED")
    if not (viewer.languages & target.languages):
        return Decision(False, "NO_SHARED_LANGUAGE")
    if target.invites_from == "nobody" or (
            target.invites_from == "same_country" and (not viewer.country or viewer.country != target.country)):
        return Decision(False, "INVITES_CLOSED")
    return ALLOWED


def see_decision(viewer, target, pair):
    return _see(viewer, target, pair)


def invite_decision(sender, recipient, pair):
    return _see(sender, recipient, pair)


def message_decision(sender, other, pair):
    if sender.id == other.id:
        return Decision(False, "SELF")
    if pair.blocked:
        return Decision(False, "BLOCKED")
    if sender.suspended:
        return Decision(False, "SOCIAL_SUSPENDED")
    if not pair.contact:
        return Decision(False, "NOT_CONTACTS")
    return ALLOWED


# --- loading facts -----------------------------------------------------------------------------------------------------

def load_user(db, user_id, now=None):
    now = now or utcnow()
    user = db.users.find_one({"_id": user_id}, {"date_of_birth": 1, "email_verified": 1, "create_date": 1,
                                                "social_suspended_until": 1})
    profile = db.profiles.find_one({"_id": user_id}, {"social": 1, "languages": 1, "country": 1}) or {}
    if user is None:
        return UserFacts(id=user_id)
    values = db["values"].count_documents({"user_id": user_id, "archived_at": None})
    verdict = eligibility_check(user, profile, values, now)
    social = profile.get("social") or {}
    return UserFacts(
        id=user_id, eligible=verdict.eligible, suspended="SOCIAL_SUSPENDED" in verdict.codes,
        discoverable=bool(social.get("discoverable")), languages=frozenset(profile.get("languages") or ()),
        country=profile.get("country"), invites_from=social.get("invites_from") or "matches")


def load_pair(db, a, b, now=None):
    if a == b:
        return PairFacts()
    now = now or utcnow()
    key = pair_key(a, b)
    return PairFacts(
        blocked=db[BLOCKS].count_documents({"$or": [{"blocker": a, "blocked": b}, {"blocker": b, "blocked": a}]},
                                           limit=1) > 0,
        contact=db[CONTACTS].count_documents({"pair_key": key, "active": True}, limit=1) > 0,
        pending_invite=db[INVITES].count_documents({"pair_key": key, "status": "pending"}, limit=1) > 0,
        cooldown=db[COOLDOWNS].count_documents({"pair_key": key, "until": {"$gt": now}}, limit=1) > 0,
        reported=reported_either_way(db, a, b),
    )


def load_users(db, user_ids, now=None):
    """{id: UserFacts} for many users in a few queries (the matching job). Unknown ids get default (ineligible) facts."""
    now = now or utcnow()
    ids = list(dict.fromkeys(user_ids))
    users = {u["_id"]: u for u in db.users.find({"_id": {"$in": ids}}, {
        "date_of_birth": 1, "email_verified": 1, "create_date": 1, "social_suspended_until": 1})}
    profiles = {p["_id"]: p for p in db.profiles.find({"_id": {"$in": ids}},
                                                      {"social": 1, "languages": 1, "country": 1})}
    counts = {row["_id"]: row["n"] for row in db["values"].aggregate([
        {"$match": {"user_id": {"$in": ids}, "archived_at": None}}, {"$group": {"_id": "$user_id", "n": {"$sum": 1}}}])}
    out = {}
    for uid in ids:
        user, profile = users.get(uid), profiles.get(uid) or {}
        if user is None:
            out[uid] = UserFacts(id=uid)
            continue
        verdict = eligibility_check(user, profile, counts.get(uid, 0), now)
        social = profile.get("social") or {}
        out[uid] = UserFacts(
            id=uid, eligible=verdict.eligible, suspended="SOCIAL_SUSPENDED" in verdict.codes,
            discoverable=bool(social.get("discoverable")), languages=frozenset(profile.get("languages") or ()),
            country=profile.get("country"), invites_from=social.get("invites_from") or "matches")
    return out


def load_pairs(db, a, others, now=None):
    """{other: PairFacts} between `a` and many others in five queries (the matching job)."""
    now = now or utcnow()
    others = [o for o in dict.fromkeys(others) if o != a]
    keys = {pair_key(a, o): o for o in others}
    blocked = {d["blocked"] if d["blocker"] == a else d["blocker"] for d in db[BLOCKS].find(
        {"$or": [{"blocker": a, "blocked": {"$in": others}}, {"blocked": a, "blocker": {"$in": others}}]})}
    contact = {keys[d["pair_key"]] for d in db[CONTACTS].find({"pair_key": {"$in": list(keys)}, "active": True},
                                                              {"pair_key": 1})}
    pending = {keys[d["pair_key"]] for d in db[INVITES].find({"pair_key": {"$in": list(keys)}, "status": "pending"},
                                                             {"pair_key": 1})}
    cooling = {keys[d["pair_key"]] for d in db[COOLDOWNS].find({"pair_key": {"$in": list(keys)}, "until": {"$gt": now}},
                                                               {"pair_key": 1})}
    reported = {d["target_user"] if d["reporter"] == a else d["reporter"] for d in db[ABUSE_REPORTS].find(
        {"$or": [{"reporter": a, "target_user": {"$in": others}}, {"target_user": a, "reporter": {"$in": others}}]},
        {"reporter": 1, "target_user": 1})}
    return {o: PairFacts(blocked=o in blocked, contact=o in contact, pending_invite=o in pending, cooldown=o in cooling,
                         reported=o in reported) for o in others}


def blocked_either_way(db, a, b):
    return db[BLOCKS].count_documents({"$or": [{"blocker": a, "blocked": b}, {"blocker": b, "blocked": a}]},
                                      limit=1) > 0


def can_see(db, viewer_id, target_id, now=None):
    return see_decision(load_user(db, viewer_id, now), load_user(db, target_id, now),
                        load_pair(db, viewer_id, target_id, now))


def can_invite(db, sender_id, recipient_id, now=None):
    return invite_decision(load_user(db, sender_id, now), load_user(db, recipient_id, now),
                           load_pair(db, sender_id, recipient_id, now))


def can_message(db, sender_id, other_id, now=None):
    return message_decision(load_user(db, sender_id, now), load_user(db, other_id, now),
                            load_pair(db, sender_id, other_id, now))
