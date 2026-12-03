"""Experiments (I-14.10): variants through flags, exposure events, statistics, admin API."""
import datetime
import random

import pytest

from conftest import APP, auth, insert_user, make_admin
from experiments import expose
from experiments.service import results
from experiments.stats import analyse, prob_better, sample_size, z_test
from flags import service as flag_service

API = "/api/v1/admin/experiments"
FLAG = {"_id": "onboarding_layout", "type": "variant", "enabled": True, "rollout": 100,
        "variants": [{"key": "a", "weight": 1}, {"key": "b", "weight": 1}], "default_variant": "a",
        "targeting": {"locales": [], "roles": [], "cohorts": []}, "salt": "onboarding_layout", "version": 1}
EXP = {"_id": "onb_test", "flag": "onboarding_layout", "control": "a", "metric": "onboarding_completed",
       "baseline": 0.3, "mde": 0.1, "hypothesis": "Layout b finishes onboarding more often."}


# --- statistics ---------------------------------------------------------------------------------------------------

def test_sample_size_matches_the_textbook_formula():
    assert sample_size(0.2, 0.05) == 1094                       # two-sided α 0.05, power 0.8
    assert sample_size(0.2, 0.05, comparisons=2) > 1094          # Bonferroni with two treatment arms
    with pytest.raises(ValueError):
        sample_size(0.9, 0.2)


def test_z_test_and_bayes():
    z, p = z_test(100, 1000, 130, 1000)
    assert round(z, 2) == 2.1 and 0.03 < p < 0.04
    assert z_test(0, 0, 1, 10) == (0.0, 1.0) and z_test(0, 10, 0, 10) == (0.0, 1.0)
    assert prob_better(100, 1000, 130, 1000) > 0.97
    assert prob_better(100, 1000, 130, 1000) == prob_better(100, 1000, 130, 1000)   # seeded: deterministic
    assert 0.4 < prob_better(50, 500, 50, 500) < 0.6


def test_simulated_aa_tests_show_no_false_winner_beyond_alpha():
    """Acceptance: A/A with the pre-registered sample, analysed once: false winners stay within α."""
    rng = random.Random(1405)
    runs, n, rate, alpha = 400, 1000, 0.3, 0.05
    winners = 0
    for _ in range(runs):
        a = sum(rng.random() < rate for _ in range(n))
        b = sum(rng.random() < rate for _ in range(n))
        winners += analyse({"a": (a, n), "b": (b, n)}, "a", alpha=alpha, min_sample=n, draws=0)["winner"] is not None
    assert winners / runs <= alpha + 0.02                     # binomial noise around 5 %
    # Peeking before the pre-registered sample never declares a winner, however lopsided the early numbers.
    early = analyse({"a": (5, 50), "b": (25, 50)}, "a", alpha=alpha, min_sample=n)
    assert (early["verdict"], early["winner"]) == ("collecting", None)


def test_a_real_effect_is_found_and_bonferroni_applies():
    out = analyse({"a": (300, 1000), "b": (400, 1000), "c": (310, 1000)}, "a", alpha=0.05, min_sample=1000)
    assert out["winner"] == "b" and out["verdict"] == "winner" and out["adjusted_alpha"] == 0.025
    assert [c["significant"] for c in out["comparisons"]] == [True, False]


# --- exposures and results ----------------------------------------------------------------------------------------

@pytest.fixture
def setup(db):
    db.flags.insert_one(dict(FLAG))
    flag_service.bump_version(db)


def _user(db, uid, consent=True):
    return insert_user(db, user_id=uid, email=f"{uid}@example.com", analytics_consent=consent)


def test_expose_only_while_running_and_only_for_the_audience(db, setup):
    with APP.test_request_context("/"):
        _expose_checks(db)
    db.flags.update_one({"_id": "onboarding_layout"}, {"$set": {"rollout": 0}})
    flag_service.bump_version(db)
    with APP.test_request_context("/"):                         # flags are read once per request
        assert expose("onb_test", db.users.find_one({"_id": "x1"}), db) is None   # outside the rollout


def _expose_checks(db):
    from analytics.tracking import EVENTS_COLLECTION
    user = _user(db, "x1")
    db.experiments.insert_one({**EXP, "status": "draft", "alpha": 0.05, "power": 0.8})
    assert expose("onb_test", user, db) is None
    db.experiments.update_one({"_id": "onb_test"}, {"$set": {"status": "running"}})
    arm = expose("onb_test", user, db)
    assert arm in ("a", "b") and arm == flag_service.variant("onboarding_layout", user, db)
    event = db[EVENTS_COLLECTION].find_one({"name": "experiment_exposed"})
    assert event["props"] == {"experiment": "onb_test", "variant": arm} and event["actor"].startswith("u:")


def test_results_count_users_by_first_exposure_and_later_conversions(db, setup):
    start = datetime.datetime(2026, 11, 1)
    exp = {**EXP, "status": "running", "alpha": 0.05, "power": 0.8, "min_sample_per_arm": 2, "started_at": start}
    ev = lambda name, actor, day, **props: {"_id": f"{name}{actor}{day}{len(props)}", "name": name, "actor": actor,  # noqa: E731
                                            "ts": start + datetime.timedelta(days=day), "props": props}
    db.events.insert_many([
        ev("experiment_exposed", "u:1", 1, experiment="onb_test", variant="a"),
        ev("experiment_exposed", "u:1", 2, experiment="onb_test", variant="a"),   # repeat exposure: one user
        ev("experiment_exposed", "u:2", 1, experiment="onb_test", variant="a"),
        ev("experiment_exposed", "u:3", 1, experiment="onb_test", variant="b"),
        ev("experiment_exposed", "u:4", 1, experiment="onb_test", variant="b"),
        ev("experiment_exposed", "u:5", 1, experiment="onb_test", variant="a"),   # saw both arms: excluded
        ev("experiment_exposed", "u:5", 2, experiment="onb_test", variant="b"),
        ev("experiment_exposed", "u:9", -3, experiment="onb_test", variant="a"),  # before the start
        ev("experiment_exposed", "u:7", 1, experiment="other", variant="a"),
        ev("onboarding_completed", "u:1", 3), ev("onboarding_completed", "u:3", 2),
        ev("onboarding_completed", "u:4", 2), ev("onboarding_completed", "u:2", 0),  # before exposure: no
        {"_id": "anon", "name": "experiment_exposed", "actor": None, "ts": start, "props": {"experiment": "onb_test",
                                                                                              "variant": "b"}},
    ])
    out = results(db, exp, now=start + datetime.timedelta(days=10))
    arms = {a["variant"]: (a["conversions"], a["users"]) for a in out["arms"]}
    assert arms == {"a": (1, 2), "b": (2, 2)} and out["excluded_users"] == 1 and out["ready"] is True


# --- admin API ----------------------------------------------------------------------------------------------------

def test_admin_lifecycle_preregistration_and_audit(client, db, setup):
    admin = make_admin(db)
    assert client.post(API, headers=admin, json={**EXP, "metric": "nope"}).get_json()["fields"][0]["field"] == "metric"
    assert client.post(API, headers=admin, json={**EXP, "control": "z"}).status_code == 400
    assert client.post(API, headers=admin, json={**EXP, "mde": 0}).status_code == 400
    assert client.post(API, headers=admin, json={**EXP, "extra": 1}).status_code == 400
    res = client.post(API, headers=admin, json=EXP)
    assert res.status_code == 201 and res.get_json()["status"] == "draft"
    assert client.post(API, headers=admin, json=EXP).get_json()["code"] == "EXPERIMENT_EXISTS"
    assert client.patch(f"{API}/onb_test", headers=admin, json={"mde": 0.05}).status_code == 200   # draft: editable
    started = client.post(f"{API}/onb_test/start", headers=admin).get_json()
    assert started["status"] == "running" and started["min_sample_per_arm"] == sample_size(0.3, 0.05)
    locked = client.patch(f"{API}/onb_test", headers=admin, json={"mde": 0.2})
    assert (locked.status_code, locked.get_json()["code"]) == (409, "EXPERIMENT_LOCKED")
    assert client.patch(f"{API}/onb_test", headers=admin, json={"description": "ok"}).status_code == 200
    assert client.delete(f"{API}/onb_test", headers=admin).status_code == 409
    results_ = client.get(f"{API}/onb_test/results", headers=admin).get_json()
    assert results_["verdict"] == "collecting" and {a["variant"] for a in results_["arms"]} == {"a", "b"}
    client.post(API, headers=admin, json={**EXP, "_id": "second"})
    assert client.post(f"{API}/second/start", headers=admin).get_json()["code"] == "EXPERIMENT_STATE"
    assert client.post(f"{API}/onb_test/stop", headers=admin).get_json()["status"] == "stopped"
    assert client.delete(f"{API}/second", headers=admin).status_code == 204
    actions = [e["action"] for e in db.audit_log.find({"target_type": "experiment"}).sort("_id", 1)]
    assert set(actions) == {"experiment.create", "experiment.update", "experiment.start", "experiment.stop",
                            "experiment.delete"}


def test_spa_reports_exposure(client, db, setup):
    _user(db, "x2")
    db.experiments.insert_one({**EXP, "status": "running", "alpha": 0.05, "power": 0.8})
    res = client.post("/api/v1/me/experiments/onb_test/exposure", headers=auth("x2"))
    assert res.status_code == 200 and res.get_json()["variant"] in ("a", "b")
    assert client.post("/api/v1/me/experiments/none/exposure", headers=auth("x2")).get_json()["variant"] is None
    assert client.post("/api/v1/me/experiments/onb_test/exposure").status_code == 401
