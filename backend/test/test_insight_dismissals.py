"""Dismiss or snooze an insight (I-02.16)."""


from freezegun import freeze_time

from helpers import body, goal_doc, value_doc
from report.insights import without_dismissed


def codes(r):
    return {i["code"]: i for i in r["insights"]["problems"]}


def seed(db):
    db.values.insert_many([value_doc(_id="v1", weight=5), value_doc(_id="v2", title="Lonely", weight=3),
                           value_doc(_id="v3", title="Quiet", weight=2)])
    db.goals.insert_one(goal_doc(_id="g1", value_id="v1"))


@freeze_time("2024-05-01 12:00:00")
def test_dismissed_entity_disappears_and_returns_after_until(client, db, headers):
    seed(db)
    before = codes(body(client.get("/users/u1/report", headers=headers)))
    assert before["VALUES_WITHOUT_GOALS"]["entity_ids"] == ["v2", "v3"]
    resp = client.put("/users/u1/insights/VALUES_WITHOUT_GOALS/v2/dismiss", headers=headers, json={})
    assert resp.status_code == 200 and body(resp)["until"].startswith("2024-05-31")
    after = codes(body(client.get("/users/u1/report", headers=headers)))
    assert after["VALUES_WITHOUT_GOALS"]["entity_ids"] == ["v3"] and after["VALUES_WITHOUT_GOALS"]["params"]["count"] == 1
    client.put("/users/u1/insights/VALUES_WITHOUT_GOALS/v3/dismiss", headers=headers, json={"until": "2024-05-10T00:00:00"})
    assert "VALUES_WITHOUT_GOALS" not in codes(body(client.get("/users/u1/report", headers=headers)))
    with freeze_time("2024-05-11 00:00:00"):
        back = codes(body(client.get("/users/u1/report", headers=headers)))
        assert back["VALUES_WITHOUT_GOALS"]["entity_ids"] == ["v3"]
    with freeze_time("2024-06-01 00:00:00"):
        assert codes(body(client.get("/users/u1/report", headers=headers)))["VALUES_WITHOUT_GOALS"]["entity_ids"] == ["v2", "v3"]


@freeze_time("2024-05-01 12:00:00")
def test_restore_validation_and_ttl(client, db, headers, other_user):
    seed(db)
    client.put("/users/u1/insights/VALUES_WITHOUT_GOALS/v2/dismiss", headers=headers)
    assert body(client.delete("/users/u1/insights/VALUES_WITHOUT_GOALS/v2/dismiss", headers=headers))["restored"]
    assert codes(body(client.get("/users/u1/report", headers=headers)))["VALUES_WITHOUT_GOALS"]["entity_ids"] == ["v2", "v3"]
    assert client.put("/users/u1/insights/NOPE/v2/dismiss", headers=headers).status_code == 404
    bad = client.put("/users/u1/insights/FOCUS/_/dismiss", headers=headers, json={"until": "yesterday"})
    assert body(bad)["code"] == "INVALID_DATE"
    past = client.put("/users/u1/insights/FOCUS/_/dismiss", headers=headers, json={"until": "2024-04-01T00:00:00"})
    assert body(past)["code"] == "INVALID_DATE"
    far = client.put("/users/u1/insights/FOCUS/_/dismiss", headers=headers, json={"until": "2030-01-01T00:00:00"})
    assert body(far)["until"].startswith("2025-05-01")                      # capped at a year
    assert client.put("/users/u2/insights/FOCUS/_/dismiss", headers=headers).status_code == 403
    assert db.insight_dismissals.index_information()["ttl_until"]["expireAfterSeconds"] == 0


def test_filter_whole_insights_and_targets():
    result = {"problems": [
        {"code": "FOCUS", "severity": 1, "entity_ids": [], "params": {}, "priority": 5},
        {"code": "GOALS_WITHOUT_TARGETS", "severity": 2, "entity_ids": ["g1", "g2"], "priority": 8,
         "params": {"count": 2, "missing": {"g1": ["min"], "g2": ["max"]}}},
    ], "top": [], "wins": [{"code": "WINS", "severity": 1, "entity_ids": ["g9"], "params": {"count": 1}, "priority": 1}]}
    out = without_dismissed(result, {("FOCUS", "_"), ("GOALS_WITHOUT_TARGETS", "g1"), ("WINS", "g9")})
    assert [i["code"] for i in out["problems"]] == ["GOALS_WITHOUT_TARGETS"] and out["wins"] == []
    assert out["problems"][0]["params"] == {"count": 1, "missing": {"g2": ["max"]}}
    assert out["top"] == out["problems"]
    assert without_dismissed(result, set())["problems"] == result["problems"]
