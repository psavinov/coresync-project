"""Match score, explanation and versioned weights (I-06.06, plans/06 §6.2)."""
import json

import pytest

from db.model.profile import INTENTS
from social import scoring
from social.scoring import MatchProfile, cosine, intent_fit, jaccard, score


def test_weights_file_versions_sum_to_one():
    config = json.loads(scoring.WEIGHTS_FILE.read_text())
    assert config["current"] in config["versions"]
    for version in config["versions"].values():
        assert set(version["weights"]) == set(scoring.COMPONENTS)
        assert sum(version["weights"].values()) == pytest.approx(1.0)
    with pytest.raises(KeyError):
        scoring.params("nope")


def test_components():
    assert cosine({"a": 5, "b": 1}, {"a": 5, "b": 1}) == pytest.approx(1)
    assert cosine({"a": 1}, {"b": 1}) == 0 and cosine({}, {}) == 0
    assert cosine({"a": 5, "b": 1}, {"a": 1, "b": 5}) < cosine({"a": 5, "b": 1}, {"a": 4, "b": 1})   # importance
    assert jaccard({"x", "y"}, {"y", "z"}) == pytest.approx(1 / 3) and jaccard(set(), set()) == 0


def test_mentor_mentee_complement_scores_1():
    assert intent_fit({"mentor"}, {"mentee"}) == (1.0, "mentor_mentee")
    assert intent_fit({"mentee"}, {"mentor", "discussion"}) == (1.0, "mentor_mentee")
    assert intent_fit({"accountability_partner"}, {"accountability_partner"}) == (1.0, "accountability_partner")
    assert intent_fit({"mentor"}, {"mentor"}) == (0.5, None)                       # same role twice: partial
    assert intent_fit({"just_browsing"}, {"discussion"}) == (0.5, None)
    assert intent_fit(set(), {"mentor"}) == (0.0, None)
    for a in INTENTS:
        for b in INTENTS:
            assert intent_fit({a}, {b}) == intent_fit({b}, {a})                     # symmetric


def test_identical_active_neighbours_score_1_and_strangers_0():
    p = MatchProfile(values={"family": 5, "health": 3}, goals={"run-5k", "cat:health"}, intents={"mentor"},
                     country="ES", city_id="3117735", utc_offset_hours=1, life_stage="parent_young_kids",
                     days_inactive=0, streak_days=10)
    twin = MatchProfile(**{**p.__dict__, "intents": {"mentee"}})
    result = score(p, twin)
    assert result["score"] == pytest.approx(1.0) and result["badge"] == "very_similar"
    stranger = MatchProfile(values={"career": 1}, goals={"cat:career"}, country="JP", utc_offset_hours=9)
    assert score(p, stranger)["score"] == 0 and score(p, stranger)["explanation"] == []


def test_formula_weights_and_proximity_levels():
    u = MatchProfile(values={"family": 1}, country="ES", city_id="1", utc_offset_hours=1)
    assert score(u, MatchProfile(values={"family": 1}, country="ES", city_id="1"))["score"] == pytest.approx(0.55)
    assert score(u, MatchProfile(values={"family": 1}, country="ES"))["score"] == pytest.approx(0.45 + 0.07)
    assert score(u, MatchProfile(values={"family": 1}, country="PT", utc_offset_hours=0))["score"] == \
        pytest.approx(0.45 + 0.04)
    assert score(u, MatchProfile(values={"family": 1}, country="US", utc_offset_hours=-5))["score"] == \
        pytest.approx(0.45)


def test_activity_decays():
    u = MatchProfile()
    def act(days, streak=0):
        return score(u, MatchProfile(days_inactive=days, streak_days=streak))["components"]["activity"]
    assert act(1) == pytest.approx(0.7) and act(1, 7) == pytest.approx(1.0)
    assert act(30) == 0 and act(None) == 0 and 0 < act(16) < 0.7


def test_explanation_from_top_contributors():
    u = MatchProfile(values={"family": 5, "health": 4, "growth": 1, "fun": 1}, goals={"cat:health", "g1"},
                     intents={"accountability_partner"}, country="ES")
    c = MatchProfile(values={"family": 5, "health": 3, "growth": 2, "fun": 1}, goals={"cat:health", "g2"},
                     intents={"accountability_partner", "discussion"}, country="FR")
    result = score(u, c)
    assert result["explanation"] == [
        {"kind": "values", "keys": ["family", "health", "growth"]},                 # top 3 by shared importance
        {"kind": "intent", "key": "accountability_partner"},
        {"kind": "goal_categories", "keys": ["health"]},
    ]
    assert result["shared"] == {"values": ["family", "health", "growth", "fun"], "goal_categories": ["health"],
                                "intents": ["accountability_partner"]}
    assert result["algo_version"] == scoring.current_version()
    assert 0 <= result["score"] <= 1 and result["badge"] in ("similar", "very_similar")


def test_score_total_equals_full_score():
    """I-06.25: the job ranks with score_total; it must agree with score()["score"]."""
    import random

    from social.scoring import MatchProfile, score, score_total
    rng = random.Random(5)
    keys, intents = ["family", "health", "growth", "career", "fun", "music"], ["discussion", "mentor", "mentee", "buddy"]

    def person():
        return MatchProfile(values={k: rng.uniform(0.1, 5) for k in rng.sample(keys, rng.randint(1, 5))},
                            goals={f"cat:{k}" for k in rng.sample(keys, rng.randint(0, 3))},
                            intents=set(rng.sample(intents, rng.randint(0, 2))), country=rng.choice(["ES", "DE", None]),
                            city_id=rng.choice(["c1", "c2", None]), utc_offset_hours=rng.choice([0, 1, 5, None]),
                            life_stage=rng.choice(["student", "parent", None]), days_inactive=rng.choice([None, 1, 20, 90]),
                            streak_days=rng.randint(0, 40))
    for _ in range(300):
        u, c = person(), person()
        assert score_total(u, c) == score(u, c)["score"]
