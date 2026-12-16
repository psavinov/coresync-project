"""Report engine v2 (I-02.06): alignment, effort share, status and follow-through."""
import datetime as dt

import pytest
from hypothesis import given, settings, strategies as st

from report import engine, rules
from report.engine import compute, effort_shares, value_status

TODAY = dt.date(2024, 5, 31)


def value(_id, weight):
    return {"_id": _id, "weight": weight, "title": _id.title()}


def goal(_id, value_id, weight=3, achieved=False):
    return {"_id": _id, "value_id": value_id, "weight": weight, "achieved": achieved}


def daily(_id, goal_id, value_id, start=dt.datetime(2024, 5, 1, 8)):
    return {"_id": _id, "goal_id": goal_id, "value_id": value_id, "repeat": True, "repeat_rule": "daily",
            "start_date": start, "end_date": None}


def done_logs(action_id, days, status="done"):
    return [{"action_id": action_id, "occurrence_date": (TODAY - dt.timedelta(days=d)).isoformat(), "status": status}
            for d in days]


def test_empty_user():
    result = compute([], [], [], [], TODAY)
    assert result["alignment"] is None and result["follow_through"] is None and result["by_value"] == {}
    assert result["effort_basis"] == "goals" and result["algorithm_version"] == rules.ALGORITHM_VERSION


def test_values_without_goals_are_none_and_score_the_gap():
    result = compute([value("v1", 3), value("v2", 1)], [], [], [], TODAY)
    assert {v["status"] for v in result["by_value"].values()} == {"none"}
    assert result["by_value"]["v1"]["importance"] == 0.75
    assert result["alignment"] == 50          # all effort shares 0 → gap = 1 → 100·(1 − ½)


def test_a_value_with_one_importance_5_goal_and_no_actions_is_no_longer_perfect():
    values = [value("health", 5), value("family", 5)]
    goals = [goal("g1", "health", weight=5), goal("g2", "family")]
    actions = [daily("a2", "g2", "family")]
    result = compute(values, goals, actions, [], TODAY)
    health = result["by_value"]["health"]
    assert health["effort"] == 0.0 and health["status"] == "needs_attention"
    assert result["by_value"]["family"]["status"] == "over_invested"
    assert result["alignment"] == 50 and result["effort_basis"] == "planned"


def test_no_actions_anywhere_falls_back_to_goal_counts():
    values = [value("v1", 2), value("v2", 2)]
    goals = [goal("g1", "v1"), goal("g2", "v2")]
    result = compute(values, goals, [], [], TODAY)
    assert result["effort_basis"] == "goals"
    assert all(v["status"] == "aligned" for v in result["by_value"].values())
    assert result["alignment"] == 100


def test_planned_and_done_are_blended_and_weighted_by_goal_importance():
    values = [value("v1", 1), value("v2", 1)]
    goals = [goal("g1", "v1", weight=6), goal("g2", "v2", weight=3)]     # factor 2 vs 1
    actions = [daily("a1", "g1", "v1"), daily("a2", "g2", "v2")]
    logs = done_logs("a1", range(10)) + done_logs("a2", range(10))
    result = compute(values, goals, actions, logs, TODAY)
    v1 = result["by_value"]["v1"]
    assert result["effort_basis"] == "blend"
    assert v1["inputs"]["planned"] == 60 and v1["inputs"]["planned_total"] == 90      # 30 days × 2, + 30 × 1
    assert v1["inputs"]["done"] == 20 and v1["inputs"]["done_total"] == 30
    assert v1["effort"] == pytest.approx(0.5 * 60 / 90 + 0.5 * 20 / 30)
    assert v1["status"] == "over_invested" and result["by_value"]["v2"]["status"] == "needs_attention"


def test_achieved_goals_and_their_actions_are_not_effort():
    values = [value("v1", 1), value("v2", 1)]
    goals = [goal("g1", "v1", achieved=True), goal("g2", "v2")]
    actions = [daily("a1", "g1", "v1"), daily("a2", "g2", "v2")]
    result = compute(values, goals, actions, [], TODAY)
    assert result["by_value"]["v1"]["inputs"]["planned"] == 0
    assert result["by_value"]["v1"]["status"] == "needs_attention"


def test_only_done_effort_when_nothing_is_planned_ahead():
    values = [value("v1", 1), value("v2", 1)]
    goals = [goal("g1", "v1"), goal("g2", "v2")]
    ended = daily("a1", "g1", "v1")
    ended["end_date"] = dt.datetime(2024, 5, 20, 9)                      # nothing in the next 30 days
    result = compute(values, goals, [ended], done_logs("a1", [11, 12]), TODAY)
    assert result["effort_basis"] == "done"
    assert result["by_value"]["v1"]["effort"] == 1.0


def test_extreme_distribution_scores_low():
    values = [value("v1", 5), value("v2", 1)]
    goals = [goal("g1", "v1"), goal("g2", "v2")]
    actions = [daily("a2", "g2", "v2")]                                  # all effort on the least important value
    result = compute(values, goals, actions, done_logs("a2", range(30)), TODAY)
    assert result["alignment"] == round(100 * (1 - (abs(5 / 6 - 0) + abs(1 / 6 - 1)) / 2))
    assert result["alignment"] < 20


def test_follow_through_over_28_days_with_inputs():
    values = [value("v1", 1)]
    goals = [goal("g1", "v1")]
    actions = [daily("a1", "g1", "v1", start=dt.datetime(2024, 1, 1, 8))]
    logs = done_logs("a1", range(14)) + done_logs("a1", [14, 15], "skipped") + done_logs("a1", [40])   # day 40: outside
    result = compute(values, goals, actions, logs, TODAY)
    assert result["follow_through"] == 14 / 28
    ft = result["inputs"]["follow_through"]
    assert ft == {"from": "2024-05-04", "to": "2024-05-31", "expected": 28, "done": 14, "skipped": 2}
    assert result["inputs"]["rules"]["ALIGNED_BAND"] == rules.ALIGNED_BAND


def test_status_boundaries_and_helpers():
    assert value_status(0.5, 0.5, False) == "none"
    assert value_status(0.5, 0.5 + rules.ALIGNED_BAND / 2, True) == "aligned"
    assert value_status(0.5, 0.5 - rules.ALIGNED_BAND * 1.01, True) == "needs_attention"
    assert value_status(0.5, 0.5 + rules.ALIGNED_BAND * 1.01, True) == "over_invested"
    assert effort_shares([], [], {}, {}) == ({}, "goals")
    assert engine.alignment_score({}, {}) is None


def test_actions_of_unknown_values_are_ignored():
    values = [value("v1", 1)]
    goals = [goal("g1", "v1"), goal("g9", "gone")]
    actions = [daily("a1", "g1", "v1"), daily("a9", "g9", "gone")]
    result = compute(values, goals, actions, [], TODAY)
    assert result["by_value"]["v1"]["inputs"]["planned"] == 30


# --- RP-02: points lost per value -------------------------------------------------------------------------------


@settings(max_examples=150, deadline=None)
@given(st.lists(st.tuples(st.integers(1, 5), st.integers(0, 4), st.integers(0, 6)), min_size=1, max_size=8))
def test_points_lost_add_up_to_100_minus_the_unrounded_score(rows):
    """Random values (weight, goals, daily actions): Σ points_lost = 100 − 100·(1 − ½Σ|I − E|), score within ½ of it."""
    values = [value(f"v{i}", w) for i, (w, _, _) in enumerate(rows)]
    goals = [goal(f"g{i}-{j}", f"v{i}") for i, (_, n, _) in enumerate(rows) for j in range(n)]
    actions = [daily(f"a{i}-{k}", f"g{i}-0", f"v{i}") for i, (_, n, k_max) in enumerate(rows) if n for k in range(k_max)]
    m = compute(values, goals, actions, [], TODAY)
    lost = sum(v["points_lost"] for v in m["by_value"].values())
    unrounded = 100 * (1 - sum(abs(v["importance"] - v["effort"]) for v in m["by_value"].values()) / 2)
    assert abs(lost - (100 - unrounded)) < 1e-3
    assert abs((100 - lost) - m["alignment"]) <= 0.5 + 1e-3
    for v in m["by_value"].values():
        assert v["points_lost"] >= 0
        assert v["direction"] == (None if v["importance"] == v["effort"] else "under" if v["effort"] < v["importance"] else "over")


def test_points_helpers():
    assert engine.points_lost(0.5, 0.2) == 15.0 and engine.points_lost(None, 0.2) == 0.0
    assert engine.direction(0.5, 0.2) == "under" and engine.direction(0.2, 0.5) == "over" and engine.direction(0.3, 0.3) is None
    assert engine.with_points({"v": {"importance": 0.4, "effort": 0.1}})["v"] == {
        "importance": 0.4, "effort": 0.1, "points_lost": 15.0, "direction": "under"}
    assert engine.with_points(None) == {}
