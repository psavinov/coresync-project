"""Matching job (I-06.08): top-50 lists, others' rows, debounce, synchronous purges."""
import datetime as dt

import pytest
from freezegun import freeze_time

from conftest import auth, insert_user
from jobs import matching as matching_jobs
from social import matching
from social.matching import DEBOUNCE, mark_due, purge_pair, recompute_for
from social.models import Block
from social.reports import file_report
from util.profiles import ensure_profile

NOW = dt.datetime(2026, 12, 4, 12)
VALUES = ["family", "health", "growth", "career", "fun"]

@pytest.fixture(autouse=True)
def _fixed_mongo_clock(mongo_clock):
    """TTL indexes on rows stamped with the fixed dates below are checked against this, not the real calendar."""
    mongo_clock(NOW)



def member(db, uid, values=VALUES[:3], languages=("en",), discoverable=True, intents=("discussion",)):
    insert_user(db, user_id=uid, email=f"{uid}@x.io", date_of_birth=dt.datetime(1990, 1, 1), email_verified=True,
                create_date=dt.datetime(2026, 1, 1), last_active_at=NOW - dt.timedelta(days=1))
    ensure_profile(db, db.users.find_one({"_id": uid}))
    db.profiles.update_one({"_id": uid}, {"$set": {
        "handle_lc": uid, "languages": list(languages), "intents": list(intents), "country": "ES",
        "social.discoverable": discoverable, "social.consent_matching_values.granted": True,
        "derived.top_values": list(values)}})
    db["values"].insert_many([{"_id": f"{uid}-{k}", "user_id": uid, "title": k, "template_key": k, "weight": 3,
                               "archived_at": None} for k in values])


@pytest.fixture
def town(db):
    member(db, "me", VALUES)
    member(db, "a", VALUES[:4])
    member(db, "b", ["health", "growth", "music"])        # eligibility needs 3 values
    member(db, "far", VALUES[:3], languages=("ru",))               # no shared language
    member(db, "shy", VALUES[:3], discoverable=False)
    member(db, "c", ["family", "other1", "other2"])                  # only one shared value


def rows(db, viewer):
    return [r["candidate_id"] for r in db.match_candidates.find({"user_id": viewer}).sort("score", -1)]


def test_list_has_eligible_candidates_scored_with_aliases(app, db, town):
    with app.app_context():
        assert recompute_for(db, "me", NOW) == 2
    assert rows(db, "me") == ["a", "b"]
    row = db.match_candidates.find_one({"user_id": "me", "candidate_id": "a"})
    assert row["alias"] and row["algo_version"] and set(row["shared"]["values"]) == set(VALUES[:4])
    assert rows(db, "a") == ["me"] and rows(db, "b") == ["me"]       # others' rows updated too
    assert db.profiles.find_one({"_id": "me"}).get("matching_due_at") is None


def test_top_n_and_trimming_others(app, db, town, monkeypatch):
    monkeypatch.setattr(matching, "TOP_N", 1)
    with app.app_context():
        recompute_for(db, "a", NOW)
        recompute_for(db, "b", NOW)
        assert len(rows(db, "a")) == 1 and len(rows(db, "b")) == 1
        recompute_for(db, "me", NOW)
    assert rows(db, "me") == ["a"]
    assert len(rows(db, "a")) == 1 and len(rows(db, "b")) == 1


def test_blocked_pair_removed_from_both_sides_immediately(app, db, town):
    with app.app_context():
        recompute_for(db, "me", NOW)
        db.blocks.insert_one(Block(_id="x", blocker="a", blocked="me").to_bson())
        assert purge_pair(db, "a", "me") == 2
        assert "a" not in rows(db, "me") and "me" not in rows(db, "a")
        recompute_for(db, "me", NOW)                                 # and the job doesn't bring them back
        recompute_for(db, "a", NOW)
    assert "a" not in rows(db, "me") and "me" not in rows(db, "a")


def test_rows_showing_me_are_dropped_when_rules_change(app, db, town):
    with app.app_context():
        recompute_for(db, "me", NOW)
        db.profiles.update_one({"_id": "b"}, {"$set": {"languages": ["ru"]}})
        recompute_for(db, "me", NOW)
    assert rows(db, "me") == ["a"] and rows(db, "b") == []


def test_reports_and_suspension_purge(app, db, town):
    with app.app_context():
        recompute_for(db, "me", NOW)
        file_report(db, "b", "me", "card", "spam", now=NOW)
    assert "b" not in rows(db, "me") and rows(db, "b") == []


def test_opt_out_and_consent_withdrawal_purge_at_once(client, app, db, town):
    with app.app_context():
        recompute_for(db, "me", NOW)
    res = client.patch("/users/a/profile", headers=auth("a"), json={"social": {"discoverable": False}})
    assert res.status_code == 200, res.get_json()
    assert "a" not in rows(db, "me") and rows(db, "a") == []
    client.post("/users/b/consents", headers=auth("b"),
                json={"kind": "matching_values", "granted": False, "source": "settings"})
    assert rows(db, "me") == [] and rows(db, "b") == []


def test_ineligible_user_gets_no_list(app, db, town):
    with app.app_context():
        recompute_for(db, "me", NOW)
        db.users.update_one({"_id": "me"}, {"$set": {"email_verified": False}})
        assert recompute_for(db, "me", NOW) == 0
    assert db.match_candidates.count_documents({}) == 0


def test_debounce_opt_in_now_edits_in_ten_minutes(app, db, town):
    with app.app_context():
        mark_due(db, "me", NOW)
        assert db.profiles.find_one({"_id": "me"})["matching_due_at"] == NOW        # no list yet: right away
        recompute_for(db, "me", NOW)
        mark_due(db, "me", NOW)
        mark_due(db, "me", NOW + dt.timedelta(minutes=5))                            # burst: first time stands
        assert db.profiles.find_one({"_id": "me"})["matching_due_at"] == NOW + DEBOUNCE
        mark_due(db, "shy", NOW)
        assert db.profiles.find_one({"_id": "shy"}).get("matching_due_at") is None   # not discoverable
        assert matching.due_user_ids(db, NOW) == []
        assert matching.due_user_ids(db, NOW + DEBOUNCE) == ["me"]


def test_derived_recompute_marks_matching_due(app, db, town):
    from util.derived_signals import recompute
    with app.app_context():
        recompute(db, "me", NOW)
    assert db.profiles.find_one({"_id": "me"})["matching_due_at"] == NOW


def test_jobs(app, db, town):
    with app.app_context():
        with freeze_time(NOW):
            mark_due(db, "me", NOW)
            assert matching_jobs.recompute_due_matches.fn() == 1
            assert matching_jobs.recompute_active_matches.fn() == 5                # every discoverable, active user
    assert rows(db, "me") == ["a", "b"]


def test_batch_cache_gives_the_same_lists_with_fewer_loads(app, db, town, monkeypatch):
    """I-06.25: a job run shares one BatchCache; the lists match per-user recomputes, and each person loads once."""
    ids = ["me", "a", "b", "far", "c"]
    with app.app_context():
        for uid in ids:
            recompute_for(db, uid, NOW)
        plain = {uid: sorted((r["candidate_id"], r["score"]) for r in db.match_candidates.find({"user_id": uid}))
                 for uid in ids}
        db.match_candidates.delete_many({})
        loaded = []
        real = matching.load_match_profiles
        monkeypatch.setattr(matching, "load_match_profiles", lambda d, u, now=None: loaded.extend(u) or real(d, u, now))
        cache = matching.BatchCache(NOW)
        for uid in ids:
            recompute_for(db, uid, cache=cache)
    cached = {uid: sorted((r["candidate_id"], r["score"]) for r in db.match_candidates.find({"user_id": uid}))
              for uid in ids}
    assert cached == plain
    assert len(loaded) == len(set(loaded))


def test_batch_cache_is_bounded(monkeypatch):
    monkeypatch.setattr(matching.BatchCache, "MAX", 3)
    cache = matching.BatchCache(NOW)
    loader = lambda db, ids, now: {i: i.upper() for i in ids}  # noqa: E731
    assert cache._fill(cache.facts, ["a", "b"], loader, None) == {"a": "A", "b": "B"}
    assert cache._fill(cache.facts, ["c", "d"], loader, None) == {"c": "C", "d": "D"}
    assert set(cache.facts) == {"c", "d"}


def test_large_nightly_runs_fan_out_in_chunks(app, db, town, monkeypatch):
    sent = []
    monkeypatch.setattr(matching_jobs, "CHUNK", 2)
    monkeypatch.setattr(matching_jobs.recompute_match_chunk, "send", lambda ids: sent.append(list(ids)))
    with app.app_context(), freeze_time(NOW):
        assert matching_jobs.recompute_active_matches.fn() == 5
        assert [len(c) for c in sent] == [2, 2, 1] and sorted(sum(sent, [])) == sorted(matching.active_user_ids(db))
        assert matching_jobs.recompute_match_chunk.fn(sent[0]) == 2


def test_a_concurrent_duplicate_pair_does_not_fail_the_recompute(app, db, town):
    """Another chunk wrote "me sees a" between this run's delete and insert: the unique index keeps one row."""
    real = db.match_candidates.delete_many

    def delete_then_race(query, *args, **kwargs):
        out = real(query, *args, **kwargs)
        if query == {"user_id": "me"}:
            db.match_candidates.insert_one({"user_id": "me", "candidate_id": "a", "score": 0.1, "alias": "x",
                                            "computed_at": NOW})
        return out
    db.match_candidates.delete_many = delete_then_race
    with app.app_context():
        assert recompute_for(db, "me", NOW, cache=matching.BatchCache(NOW)) == 2
    assert sorted(rows(db, "me")) == ["a", "b"]
