"""Matching load test tooling (I-06.25): the generator and the timed run work at a small scale."""
import mongomock

from db.indexes import EXPECTED_INDEXES, create_indexes
from social.load_test import app_for, generate, run


def test_generator_and_timed_run():
    db = mongomock.MongoClient().db
    create_indexes(db, [spec for spec in EXPECTED_INDEXES if "expireAfterSeconds" not in spec[2]])
    assert generate(db, 150, seed=1) == 150
    assert db.users.count_documents({}) == 150 and db["values"].count_documents({}) >= 450
    with app_for("test-secret").app_context():
        stats = run(db, limit=40)
    assert stats["users"] == 40 and stats["rows"] > 0 and stats["list_size_avg"] > 0
    assert stats["per_user_ms"]["p50"] <= stats["per_user_ms"]["p95"] <= stats["per_user_ms"]["max"]


def test_candidate_index_matches_the_aggregation():
    """I-06.25: the batch's in-memory bitset index gives exactly what `candidate_ids` gives, order and cap included."""
    from social.candidates import CandidateIndex, candidate_ids
    db = mongomock.MongoClient().db
    create_indexes(db, [spec for spec in EXPECTED_INDEXES if "expireAfterSeconds" not in spec[2]])
    generate(db, 400, seed=3)
    index = CandidateIndex(db)
    users = [p["_id"] for p in db.profiles.find({}, {"_id": 1})]
    for uid in users:
        assert index.candidate_ids(db, uid) == candidate_ids(db, uid), uid
    some = next(uid for uid in users if len(candidate_ids(db, uid)) > 5)
    assert index.candidate_ids(db, some, cap=5) == candidate_ids(db, some, cap=5)
    assert index.candidate_ids(db, some, min_shared=3) == candidate_ids(db, some, min_shared=3)
