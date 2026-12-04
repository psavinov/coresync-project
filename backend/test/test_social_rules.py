"""Relationship rules (I-06.03): hard filters, and block guarantees on random graphs (Hypothesis)."""
import datetime as dt
import itertools

import mongomock
import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from conftest import insert_user
from social import pair_key
from social.models import Block, Contact, Cooldown, Invite
from social.rules import (ALLOWED, PairFacts, UserFacts, can_invite, can_message, can_see, invite_decision,
                          load_pair, message_decision, see_decision)
from util.profiles import ensure_profile

NOW = dt.datetime(2026, 12, 4, 12)
CHECKS = (see_decision, invite_decision, message_decision)


def person(uid, **kw):
    return UserFacts(**{"id": uid, "eligible": True, "discoverable": True, "languages": frozenset({"en"}),
                        "country": "ES", "invites_from": "matches", **kw})


A, B = person("a"), person("b")


def test_open_pair_may_see_and_invite_but_not_message():
    assert see_decision(A, B, PairFacts()) == ALLOWED and invite_decision(A, B, PairFacts()) == ALLOWED
    assert message_decision(A, B, PairFacts()).reason == "NOT_CONTACTS"
    assert message_decision(A, B, PairFacts(contact=True)) == ALLOWED


@pytest.mark.parametrize("viewer, target, pair, reason", [
    (A, A, PairFacts(), "SELF"),
    (A, B, PairFacts(blocked=True), "BLOCKED"),
    (A, person("b", eligible=False), PairFacts(), "NOT_ELIGIBLE"),
    (person("a", eligible=False), B, PairFacts(), "NOT_ELIGIBLE"),
    (A, person("b", discoverable=False), PairFacts(), "NOT_DISCOVERABLE"),
    (A, B, PairFacts(contact=True), "ALREADY_CONTACTS"),
    (A, B, PairFacts(pending_invite=True), "INVITE_PENDING"),
    (A, B, PairFacts(cooldown=True), "COOLDOWN"),
    (A, person("b", languages=frozenset({"ru"})), PairFacts(), "NO_SHARED_LANGUAGE"),
    (A, person("b", invites_from="nobody"), PairFacts(), "INVITES_CLOSED"),
    (A, person("b", invites_from="same_country", country="FR"), PairFacts(), "INVITES_CLOSED"),
    (person("a", country=None), person("b", invites_from="same_country"), PairFacts(), "INVITES_CLOSED"),
])
def test_each_hard_filter(viewer, target, pair, reason):
    assert see_decision(viewer, target, pair).reason == reason
    assert invite_decision(viewer, target, pair).reason == reason


def test_same_country_invites_from_allows_compatriots():
    assert see_decision(A, person("b", invites_from="same_country"), PairFacts()) == ALLOWED


def test_block_wins_over_everything():
    worst = PairFacts(blocked=True, contact=True, pending_invite=True, cooldown=True)
    for check in CHECKS:
        assert check(A, B, worst).reason == "BLOCKED" and check(B, A, worst).reason == "BLOCKED"
    assert message_decision(person("a", suspended=True), B, PairFacts(contact=True)).reason == "SOCIAL_SUSPENDED"


# --- property: random graphs --------------------------------------------------------------------------------------------

USERS = [f"u{i}" for i in range(6)]
PAIRS = list(itertools.combinations(USERS, 2))
ordered = st.tuples(st.sampled_from(USERS), st.sampled_from(USERS)).filter(lambda p: p[0] != p[1])
graphs = st.fixed_dictionaries({
    "blocks": st.sets(ordered, max_size=8),
    "contacts": st.sets(st.sampled_from(PAIRS), max_size=6),
    "invites": st.sets(ordered, max_size=6),
    "cooldowns": st.sets(st.sampled_from(PAIRS), max_size=4),
    "facts": st.fixed_dictionaries({u: st.fixed_dictionaries({
        "eligible": st.booleans(), "discoverable": st.booleans(), "suspended": st.booleans(),
        "languages": st.frozensets(st.sampled_from(["en", "ru", "es"]), max_size=2),
        "country": st.sampled_from(["ES", "RU", None]),
        "invites_from": st.sampled_from(["matches", "same_country", "nobody"])}) for u in USERS}),
})


def pair_facts(graph, a, b):
    key = pair_key(a, b)
    return PairFacts(
        blocked=(a, b) in graph["blocks"] or (b, a) in graph["blocks"],
        contact=tuple(sorted((a, b))) in graph["contacts"],
        pending_invite=any(pair_key(*i) == key for i in graph["invites"]),
        cooldown=tuple(sorted((a, b))) in graph["cooldowns"])


@settings(max_examples=300, deadline=None)
@given(graphs)
def test_blocked_pairs_never_pass_any_check_in_either_direction(graph):
    users = {u: UserFacts(id=u, **f) for u, f in graph["facts"].items()}
    for a, b in itertools.permutations(USERS, 2):
        pair = pair_facts(graph, a, b)
        decisions = [check(users[a], users[b], pair) for check in CHECKS]
        if pair.blocked:
            assert all(not d and d.reason == "BLOCKED" for d in decisions)
        if decisions[0]:                                        # visible ⇒ no relation in the way at all
            assert not (pair.contact or pair.pending_invite or pair.cooldown or pair.blocked)
            assert users[a].languages & users[b].languages
        if decisions[2]:
            assert pair.contact and not pair.blocked and not users[a].suspended


def seed(db, graph):
    for u in USERS:
        f = graph["facts"][u]
        insert_user(db, user_id=u, email=f"{u}@example.com", date_of_birth=dt.datetime(1990, 1, 1),
                    email_verified=True, create_date=dt.datetime(2026, 1, 1))
        ensure_profile(db, db.users.find_one({"_id": u}))
        db.profiles.update_one({"_id": u}, {"$set": {
            "languages": sorted(f["languages"]), "country": f["country"], "social.discoverable": f["discoverable"],
            "social.invites_from": f["invites_from"], "social.consent_matching_values.granted": True}})
        db["values"].insert_many([{"_id": f"{u}v{i}", "user_id": u, "title": f"V{i}"} for i in range(3)])
    for i, (a, b) in enumerate(graph["blocks"]):
        db.blocks.insert_one(Block(_id=f"b{i}", blocker=a, blocked=b).to_bson())
    for i, (a, b) in enumerate(graph["contacts"]):
        db.contacts.insert_one(Contact(_id=f"c{i}", users=[a, b]).to_bson())
    seen = set()
    for i, (a, b) in enumerate(graph["invites"]):
        if pair_key(a, b) not in seen:                         # the DB allows one pending invite per pair
            seen.add(pair_key(a, b))
            db.invites.insert_one(Invite(_id=f"i{i}", from_user=a, to_user=b, preset_id="p").to_bson())
    for a, b in graph["cooldowns"]:
        db.cooldowns.insert_one(Cooldown(users=[a, b], cause="declined", created_at=NOW).to_bson())


@settings(max_examples=25, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(graphs)
def test_database_loaders_agree_with_the_graph(app, graph):
    db = mongomock.MongoClient().db
    from db.indexes import EXPECTED_INDEXES, create_indexes
    create_indexes(db, [spec for spec in EXPECTED_INDEXES if "expireAfterSeconds" not in spec[2]])
    seed(db, graph)
    with app.app_context():
        for a, b in itertools.permutations(USERS, 2):
            assert load_pair(db, a, b, NOW) == pair_facts(graph, a, b)
            if pair_facts(graph, a, b).blocked:
                for check in (can_see, can_invite, can_message):
                    assert check(db, a, b, NOW).reason == "BLOCKED"


def test_db_wrappers_end_to_end(app, db):
    graph = {"blocks": set(), "contacts": set(), "invites": set(), "cooldowns": set(),
             "facts": {u: {"eligible": True, "discoverable": True, "suspended": False, "languages": frozenset({"en"}),
                           "country": "ES", "invites_from": "matches"} for u in USERS}}
    seed(db, graph)
    with app.app_context():
        assert can_see(db, "u0", "u1", NOW) and can_invite(db, "u0", "u1", NOW)
        db.blocks.insert_one(Block(_id="x", blocker="u1", blocked="u0").to_bson())
        assert can_see(db, "u0", "u1", NOW).reason == "BLOCKED" and can_invite(db, "u1", "u0", NOW).reason == "BLOCKED"
        db["values"].delete_many({"user_id": "u2"})
        assert can_see(db, "u0", "u2", NOW).reason == "NOT_ELIGIBLE"
        db.contacts.insert_one(Contact(_id="c", users=["u3", "u4"]).to_bson())
        assert can_message(db, "u3", "u4", NOW) and can_see(db, "u3", "u4", NOW).reason == "ALREADY_CONTACTS"
        db.users.update_one({"_id": "u3"}, {"$set": {"social_suspended_until": NOW + dt.timedelta(days=1)}})
        assert can_message(db, "u3", "u4", NOW).reason == "SOCIAL_SUSPENDED"
        assert can_see(db, "u5", "ghost", NOW).reason == "NOT_ELIGIBLE"


@settings(max_examples=15, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(graphs)
def test_bulk_loaders_agree_with_single_loaders(app, graph):
    from social.rules import load_pairs, load_user, load_users
    db = mongomock.MongoClient().db
    from db.indexes import EXPECTED_INDEXES, create_indexes
    create_indexes(db, [spec for spec in EXPECTED_INDEXES if "expireAfterSeconds" not in spec[2]])
    seed(db, graph)
    with app.app_context():
        bulk = load_users(db, USERS + ["ghost"], NOW)
        assert all(bulk[u] == load_user(db, u, NOW) for u in USERS + ["ghost"])
        for a in USERS:
            pairs = load_pairs(db, a, USERS, NOW)
            assert a not in pairs and all(pairs[b] == load_pair(db, a, b, NOW) for b in pairs)
