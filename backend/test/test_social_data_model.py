"""Social collections and indexes (I-06.01, plans/06 §6.3)."""
import datetime as dt

import pytest
from pydantic import ValidationError
from pymongo.errors import DuplicateKeyError

from conftest import auth, insert_user
from social import pair_key
from social.erasure import erase_social
from social.models import (AbuseReport, Block, Contact, Conversation, Cooldown, Invite, MatchCandidate, Message)

NOW = dt.datetime(2026, 12, 4, 12)


def invite(_id, a, b, **kw):
    return Invite(_id=_id, from_user=a, to_user=b, preset_id="accountability", created_at=NOW, **kw).to_bson()


def test_pair_key_is_unordered_and_strict():
    assert pair_key("b", "a") == pair_key("a", "b") == "a:b"
    for bad in (("a", "a"), ("", "b"), ("a:x", "b")):
        with pytest.raises(ValueError):
            pair_key(*bad)


def test_duplicate_pending_invite_fails_at_db_level_in_either_direction(db):
    db.invites.insert_one(invite("i1", "u1", "u2"))
    with pytest.raises(DuplicateKeyError):
        db.invites.insert_one(invite("i2", "u1", "u2"))
    with pytest.raises(DuplicateKeyError):
        db.invites.insert_one(invite("i3", "u2", "u1"))
    db.invites.update_one({"_id": "i1"}, {"$set": {"status": "declined"}})
    db.invites.insert_one(invite("i4", "u2", "u1"))                    # the old one is no longer pending
    db.invites.insert_one(invite("i5", "u1", "u3"))                    # another pair
    assert db.invites.count_documents({"status": "pending"}) == 2


def test_one_active_contact_per_pair(db):
    db.contacts.insert_one(Contact(_id="c1", users=["u2", "u1"]).to_bson())
    with pytest.raises(DuplicateKeyError):
        db.contacts.insert_one(Contact(_id="c2", users=["u1", "u2"]).to_bson())
    db.contacts.update_one({"_id": "c1"}, {"$set": {"active": False, "removed_at": NOW, "removed_by": "u1"}})
    db.contacts.insert_one(Contact(_id="c3", users=["u1", "u2"]).to_bson())
    assert db.contacts.find_one({"_id": "c3"})["users"] == ["u1", "u2"]


def test_blocks_and_cooldowns_are_unique(db):
    db.blocks.insert_one(Block(_id="b1", blocker="u1", blocked="u2").to_bson())
    db.blocks.insert_one(Block(_id="b2", blocker="u2", blocked="u1").to_bson())      # the other direction is separate
    with pytest.raises(DuplicateKeyError):
        db.blocks.insert_one(Block(_id="b3", blocker="u1", blocked="u2").to_bson())
    db.cooldowns.insert_one(Cooldown(users=["u1", "u2"], cause="declined", created_at=NOW).to_bson())
    with pytest.raises(DuplicateKeyError):
        db.cooldowns.insert_one(Cooldown(users=["u2", "u1"], cause="removed").to_bson())
    assert db.cooldowns.find_one({})["until"] == NOW + dt.timedelta(days=90)


def test_candidate_rows_are_unique_per_viewer(db):
    row = MatchCandidate(user_id="u1", candidate_id="u2", score=0.8, algo_version="v1").to_bson()
    db.match_candidates.insert_one(dict(row))
    with pytest.raises(DuplicateKeyError):
        db.match_candidates.insert_one(dict(row))
    db.match_candidates.insert_one(MatchCandidate(user_id="u2", candidate_id="u1", score=0.8, algo_version="v1").to_bson())


def test_model_rules():
    doc = invite("i1", "u2", "u1")
    assert doc["pair_key"] == "u1:u2" and doc["expires_at"] == NOW + dt.timedelta(days=14)
    assert Invite(_id="i", from_user="a", to_user="b", message="Hi", pair_key="forged").to_bson()["pair_key"] == "a:b"
    bad = [
        lambda: Invite(_id="i", from_user="u1", to_user="u1", preset_id="p"),
        lambda: Invite(_id="i", from_user="u1", to_user="u2"),                       # no preset, no message
        lambda: Invite(_id="i", from_user="u1", to_user="u2", message="x" * 201),
        lambda: Message(_id="m", conversation_id="c", sender="u1", body_enc="plain text"),   # I-13.19: ciphertext only
        lambda: Message(_id="m", conversation_id="c", sender="u1", body="hi", body_enc="enc1.k.a.b"),
        lambda: MatchCandidate(user_id="u1", candidate_id="u1", score=0.5, algo_version="v1"),
        lambda: MatchCandidate(user_id="u1", candidate_id="u2", score=1.5, algo_version="v1"),
        lambda: Block(_id="b", blocker="u1", blocked="u1"),
        lambda: AbuseReport(_id="r", reporter="u1", target_user="u1", context="card", reason="spam"),
        lambda: AbuseReport(_id="r", reporter="u1", target_user="u2", context="card", reason="nope"),
        lambda: Conversation(_id="c", contact_id="c1", participants=["u1", "u1"]),
        lambda: Contact(_id="c", users=["u1", "u2"], extra=True),
    ]
    for make in bad:
        with pytest.raises((ValidationError, ValueError)):
            make()
    assert Contact(_id="c", users=["u1", "u2"], removed_at=NOW).active is False


def seed_social(db):
    db.match_candidates.insert_many([
        MatchCandidate(user_id="gone", candidate_id="u2", score=.5, algo_version="v1").to_bson(),
        MatchCandidate(user_id="u2", candidate_id="gone", score=.5, algo_version="v1").to_bson(),
        MatchCandidate(user_id="u2", candidate_id="u3", score=.5, algo_version="v1").to_bson()])
    db.invites.insert_many([invite("i1", "gone", "u2"), invite("i2", "u3", "gone"), invite("i3", "u2", "u3")])
    db.contacts.insert_many([Contact(_id="c1", users=["gone", "u2"]).to_bson(),
                             Contact(_id="c2", users=["u2", "u3"]).to_bson()])
    db.conversations.insert_many([Conversation(_id="k1", contact_id="c1", participants=["gone", "u2"]).to_bson(),
                                  Conversation(_id="k2", contact_id="c2", participants=["u2", "u3"]).to_bson()])
    db.messages.insert_many([Message(_id="m1", conversation_id="k1", sender="u2", body_enc="enc1.k.a.b").to_bson(),
                             Message(_id="m2", conversation_id="k2", sender="u2", body_enc="enc1.k.a.b").to_bson()])
    db.blocks.insert_many([Block(_id="b1", blocker="u3", blocked="gone").to_bson(),
                           Block(_id="b2", blocker="u2", blocked="u3").to_bson()])
    db.cooldowns.insert_many([Cooldown(users=["gone", "u3"], cause="declined").to_bson(),
                              Cooldown(users=["u2", "u3"], cause="removed").to_bson()])
    db.abuse_reports.insert_many([
        AbuseReport(_id="r1", reporter="gone", target_user="u2", context="card", reason="spam").to_bson(),
        AbuseReport(_id="r2", reporter="u2", target_user="gone", context="message", reason="harassment").to_bson()])


def test_erasure_removes_all_of_the_users_social_data(db):
    seed_social(db)
    counts = erase_social(db, "gone")
    assert counts == {"match_candidates": 2, "invites": 2, "messages": 1, "conversations": 1, "contacts": 1,
                      "blocks": 1, "cooldowns": 1, "abuse_reports": 1}
    for name in ("match_candidates", "invites", "contacts", "conversations", "messages", "blocks", "cooldowns"):
        assert db[name].count_documents({}) == 1, name                  # other people's rows stay
    assert db.abuse_reports.find_one({"_id": "r2"})["target_user"] is None


def test_account_deletion_runs_social_erasure(client, db):
    insert_user(db, user_id="gone", email="gone@example.com")
    seed_social(db)
    res = client.delete("/users/gone", headers=auth("gone"), json={"password": "secret123"})
    assert res.status_code in (200, 204)
    assert db.invites.count_documents({"$or": [{"from_user": "gone"}, {"to_user": "gone"}]}) == 0
    assert db.contacts.count_documents({"users": "gone"}) == 0
