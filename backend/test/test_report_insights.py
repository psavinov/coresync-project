"""Report insight codes, severity, entities and ranking (I-02.07)."""
import datetime as dt

from report import rules
from report.insights import build, focus_insight

TODAY = dt.date(2024, 5, 31)
OLD = dt.datetime(2024, 1, 1)


def value(_id, weight=3):
    return {"_id": _id, "weight": weight}


def goal(_id, value_id, weight=3, **extra):
    base = {"_id": _id, "value_id": value_id, "weight": weight, "achieved": False, "deadline": None,
            "min": "a", "mid": "b", "max": "c", "create_date": OLD, "last_modified_date": OLD}
    return {**base, **extra}


def action(_id, goal_id, value_id):
    return {"_id": _id, "goal_id": goal_id, "value_id": value_id, "repeat": True, "repeat_rule": "daily",
            "start_date": dt.datetime(2024, 1, 1, 8)}


def recent_log(action_id, days_ago=1):
    return {"action_id": action_id, "occurrence_date": (TODAY - dt.timedelta(days=days_ago)).isoformat(), "status": "done"}


def codes(result):
    return {i["code"]: i for i in result["problems"]}


def healthy():
    values = [value("v1", 4)]
    goals = [goal("g1", "v1")]
    actions = [action("a1", "g1", "v1")]
    return values, goals, actions, [recent_log("a1")]


def test_a_healthy_plan_has_no_problems():
    result = build(*healthy(), TODAY)
    assert result == {"problems": [], "top": [], "wins": []}


def test_values_without_goals():
    values, goals, actions, logs = healthy()
    insight = codes(build(values + [value("v2", 5)], goals, actions, logs, TODAY))["VALUES_WITHOUT_GOALS"]
    assert insight == {"code": "VALUES_WITHOUT_GOALS", "severity": 3, "entity_ids": ["v2"], "params": {"count": 1},
                       "priority": 15}


def test_goals_without_targets_are_those_with_no_level_at_all():
    values, goals, actions, logs = healthy()
    goals[0].update(min=None, max="")                                      # one level is enough (I-02.27)
    assert "GOALS_WITHOUT_TARGETS" not in codes(build(values, goals, actions, logs, TODAY))
    goals[0].update(mid=None)
    insight = codes(build(values, goals, actions, logs, TODAY))["GOALS_WITHOUT_TARGETS"]
    assert insight["entity_ids"] == ["g1"] and insight["params"]["missing"] == {"g1": ["min", "mid", "max"]}
    assert insight["priority"] == 2 * 4


def test_overdue_and_due_soon():
    values, goals, actions, logs = healthy()
    goals.append(goal("g2", "v1", deadline=dt.datetime(2024, 5, 30)))
    goals.append(goal("g3", "v1", deadline=dt.datetime(2024, 6, 10)))
    goals.append(goal("g4", "v1", deadline=dt.datetime(2024, 7, 30)))       # beyond 14 days
    actions += [action("a2", "g2", "v1"), action("a3", "g3", "v1"), action("a4", "g4", "v1")]
    logs += [recent_log("a2"), recent_log("a3"), recent_log("a4")]
    found = codes(build(values, goals, actions, logs, TODAY))
    assert found["GOALS_OVERDUE"]["entity_ids"] == ["g2"]
    assert found["GOALS_DUE_SOON"]["entity_ids"] == ["g3"] and found["GOALS_DUE_SOON"]["params"]["days"] == rules.DUE_SOON_DAYS


def test_goals_with_no_actions_planned():
    values, goals, actions, logs = healthy()
    goals.append(goal("g2", "v1"))
    assert codes(build(values, goals, actions, logs, TODAY))["GOALS_NO_ACTIONS"]["entity_ids"] == ["g2"]


def test_stale_goals_have_no_check_ins_for_30_days_but_new_goals_are_not_stale():
    values = [value("v1")]
    goals = [goal("g1", "v1"), goal("g2", "v1", create_date=dt.datetime(2024, 5, 20)), goal("g3", "v1")]
    actions = [action("a1", "g1", "v1"), action("a2", "g2", "v1"), action("a3", "g3", "v1")]
    logs = [recent_log("a1", days_ago=45), recent_log("a3", days_ago=2)]
    insight = codes(build(values, goals, actions, logs, TODAY))["GOALS_STALE"]
    assert insight["entity_ids"] == ["g1"] and insight["params"]["days"] == rules.STALE_AFTER_DAYS


def test_the_three_priority_warnings_and_crowding_merge_into_one_focus_insight():
    values = [value("v1", 1), value("v2", 2), value("v4", 1), value("v3", 5)]   # 3 of 4 values low (> 70 %)
    goals = [goal(f"g{i}", "v3", weight=5) for i in range(6)]               # all high and ongoing on v3
    insight = focus_insight(values, goals, {v["_id"]: v["weight"] for v in values})
    assert insight["code"] == "FOCUS" and insight["entity_ids"] == ["v3"]
    assert insight["params"]["reasons"] == ["many_high_priority_goals", "many_low_priority_values", "too_many_ongoing_goals"]
    assert insight["params"]["goal_importance"] == {"5": 6}
    low = focus_insight([value("v1", 3)], [goal("g1", "v1", weight=1)], {"v1": 3})
    assert low["params"]["reasons"] == ["many_low_priority_goals"] and low["priority"] == 3
    assert focus_insight([value("v1", 3)], [goal("g1", "v1", weight=3)], {"v1": 3}) is None
    assert focus_insight([], [], {}) is None


def test_wins_are_recently_achieved_goals_and_never_ranked_as_problems():
    values, goals, actions, logs = healthy()
    goals.append(goal("g2", "v1", achieved=True, last_modified_date=dt.datetime(2024, 5, 20)))
    goals.append(goal("g3", "v1", achieved=True, last_modified_date=dt.datetime(2024, 3, 1)))   # too long ago
    result = build(values, goals, actions, logs, TODAY)
    assert result["wins"] == [{"code": "WINS", "severity": 1, "entity_ids": ["g2"],
                               "params": {"count": 1, "days": rules.WINS_WINDOW_DAYS}, "priority": 4}]
    assert all(i["code"] != "WINS" for i in result["problems"])


def fixture_user():
    values = [value("health", 5), value("family", 4), value("fun", 1), value("career", 2)]
    goals = [
        goal("g-run", "health", deadline=dt.datetime(2024, 5, 1)),            # overdue (3 × 5 = 15)
        goal("g-dinner", "family", min=None, mid=None, max=None),                                 # no targets (2 × 4 = 8) + no actions (2 × 4 = 8)
        goal("g-trip", "fun", deadline=dt.datetime(2024, 6, 5)),              # due soon (1 × 1)
    ]
    actions = [action("a-run", "g-run", "health"), action("a-trip", "g-trip", "fun")]
    logs = [recent_log("a-run"), recent_log("a-trip")]
    return values, goals, actions, logs


def test_top_3_is_deterministic_for_a_fixture_user():
    first = build(*fixture_user(), TODAY)
    assert [i["code"] for i in first["top"]] == ["GOALS_OVERDUE", "GOALS_NO_ACTIONS", "GOALS_WITHOUT_TARGETS"]
    assert first["problems"][3]["code"] == "VALUES_WITHOUT_GOALS"        # career: 3 × 2 = 6
    for _ in range(5):                                                     # same input → same order, every time
        assert build(*fixture_user(), TODAY) == first
    reversed_input = [list(reversed(part)) for part in fixture_user()]
    assert [i["code"] for i in build(*reversed_input, TODAY)["top"]] == [i["code"] for i in first["top"]]


def test_build_includes_focus_and_ignores_logs_of_unknown_actions():
    values = [value("v1", 3)]
    goals = [goal("g1", "v1", weight=5), goal("g2", "v1", weight=5)]
    actions = [action("a1", "g1", "v1"), action("a2", "g2", "v1")]
    logs = [recent_log("a1"), recent_log("a2"), recent_log("gone")]
    found = codes(build(values, goals, actions, logs, TODAY))
    assert list(found) == ["FOCUS"] and found["FOCUS"]["params"]["reasons"] == ["many_high_priority_goals"]
