"""Candidate generation through the value index (I-06.05)."""
import pytest

from conftest import auth, insert_user
from social import candidates
from social.candidates import candidate_ids
from util.profiles import ensure_profile


def person(db, uid, values, discoverable=True):
    db.profiles.insert_one({"_id": uid, "handle_lc": uid, "derived": {"top_values": values},
                            "social": {"discoverable": discoverable,
                                       "consent_matching_values": {"granted": discoverable}}})


@pytest.fixture
def crowd(db):
    person(db, "me", ["family", "health", "growth", "career", "fun"])
    person(db, "three", ["family", "health", "growth"])
    person(db, "two", ["health", "fun", "spirit"])
    person(db, "one", ["family", "finance"])
    person(db, "hidden", ["family", "health", "growth", "career", "fun"], discoverable=False)
    person(db, "none", [])


def test_people_sharing_at_least_two_of_my_top_five(db, crowd):
    assert candidate_ids(db, "me") == [("three", 3), ("two", 2)]


def test_index_stays_consistent_after_opt_out_and_value_changes(db, crowd):
    db.profiles.update_one({"_id": "three"}, {"$set": {"social.discoverable": False}})
    assert candidate_ids(db, "me") == [("two", 2)]
    db.profiles.update_one({"_id": "three"}, {"$set": {"social.discoverable": True}})
    db.profiles.update_one({"_id": "one"}, {"$set": {"derived.top_values": ["family", "career"]}})
    assert candidate_ids(db, "me") == [("three", 3), ("one", 2), ("two", 2)]
    db.profiles.delete_one({"_id": "two"})                            # account deleted
    assert [c for c, _ in candidate_ids(db, "me")] == ["three", "one"]


def test_consent_withdrawal_removes_from_the_index(client, db, crowd):
    insert_user(db, user_id="three", email="t@x.io")
    res = client.post("/users/three/consents", headers=auth("three"),
                      json={"kind": "matching_values", "granted": False, "source": "settings"})
    assert res.status_code in (200, 201), res.get_json()
    assert [c for c, _ in candidate_ids(db, "me")] == ["two"]


def test_cap_and_small_profiles(db, crowd, monkeypatch):
    for i in range(30):
        person(db, f"x{i:02d}", ["family", "health"])
    assert len(candidate_ids(db, "me", cap=10)) == 10
    assert candidate_ids(db, "me", cap=10)[0] == ("three", 3)
    assert candidate_ids(db, "none") == [] and candidate_ids(db, "ghost") == []
    assert candidate_ids(db, "me", top_values=["family"]) == []        # fewer than 2 values: nothing to share
    assert candidates.CAP == 2000 and candidates.MIN_SHARED == 2


def test_the_partial_index_exists(db):
    info = db.profiles.index_information()["value_index"]
    assert info["key"] == [("derived.top_values", 1)]
    assert info["partialFilterExpression"] == {"social.discoverable": True}


def test_opt_in_marks_top_values_for_a_recompute(client, db):
    import datetime as dt
    insert_user(db, user_id="u1", email="u1@x.io", date_of_birth=dt.datetime(1990, 1, 1), email_verified=True)
    ensure_profile(db, db.users.find_one({"_id": "u1"}))
    db.profiles.update_one({"_id": "u1"}, {"$set": {"social.consent_matching_values.granted": True}})
    db["values"].insert_many([{"_id": f"v{i}", "user_id": "u1", "title": f"V{i}"} for i in range(3)])
    res = client.patch("/users/u1/profile", headers=auth("u1"), json={"social": {"discoverable": True}})
    assert res.status_code == 200, res.get_json()
    assert db.profiles.find_one({"_id": "u1"})["derived_due_at"] is not None
