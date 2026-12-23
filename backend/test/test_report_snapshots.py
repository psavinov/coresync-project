"""Report snapshots: store and API (I-02.17)."""
import datetime as dt

import bson
from freezegun import freeze_time

from helpers import action_doc, body, goal_doc, value_doc, items
from report import store


def seed(db, values=8, goals=30, actions=60, days=30):
    db.values.insert_many([value_doc(_id=f"v{i}", title=f"Value {i}", weight=1 + i % 5) for i in range(values)])
    db.goals.insert_many([goal_doc(_id=f"g{i}", value_id=f"v{i % values}", title=f"Goal {i}",
                                   deadline=dt.datetime(2024, 6, 1) if i % 3 else None) for i in range(goals)])
    db.actions.insert_many([action_doc(_id=f"a{i}", goal_id=f"g{i % goals}", value_id=f"v{i % values}", repeat=True,
                                       repeat_rule="daily", start_date=dt.datetime(2024, 4, 1, 8), end_date=None)
                            for i in range(actions)])
    today = dt.date(2024, 5, 31)
    db.action_logs.insert_many([{"_id": f"l{i}-{d}", "user_id": "u1", "action_id": f"a{i}",
                                 "occurrence_date": (today - dt.timedelta(days=d)).isoformat(),
                                 "status": "done" if d % 4 else "skipped"}
                                for i in range(0, actions, 6) for d in range(days)])


@freeze_time("2024-05-31 12:00:00")
def test_snapshot_is_small_and_reproducible(db, user):
    seed(db)
    doc = store.create_snapshot(db, "u1", dt.date(2024, 5, 31))
    assert len(bson.encode(doc)) <= 20 * 1024
    assert doc["algorithm_version"] == "3.0" and doc["period"] == {"from": "2024-05-04", "to": "2024-05-31"}
    stored = db.reports.find_one({"_id": doc["_id"]})
    assert store.reproduce(stored) == stored["metrics"]
    assert stored["metrics"]["follow_through"] is not None and stored["insights"]["problems"]
    # editing data afterwards doesn't change what the snapshot reproduces
    db.values.update_many({}, {"$set": {"weight": 1}})
    db.action_logs.delete_many({})
    assert store.reproduce(db.reports.find_one({"_id": doc["_id"]})) == stored["metrics"]


def test_api_create_list_get_and_limits(client, db, headers, other_user):
    from rbac.assignments import grant
    grant(db, "u1", "advanced", granted_by="t")                     # free keeps only 4 (I-02.20)
    seed(db, values=2, goals=2, actions=2, days=3)
    created = []
    for day in range(1, 6):
        with freeze_time(f"2024-05-{day:02d} 12:00:00"):
            resp = client.post("/users/u1/reports", headers=headers)
            assert resp.status_code == 201
            created.append(body(resp))
    assert set(created[0]) == {"id", "created_at", "trigger", "algorithm_version", "period", "alignment",
                               "follow_through", "insights", "by_value", "values", "goals_achieved"}
    assert sorted(created[0]["values"]) == ["v0", "v1"] and created[0]["goals_achieved"] == []
    assert set(created[0]["by_value"]["v0"]) == {"importance", "effort"}
    listed = items(client.get("/users/u1/reports?limit=2", headers=headers))
    assert sorted(listed[0]["values"]) == ["v0", "v1"]                 # the list keeps values/goals for markers
    assert [r["id"] for r in listed] == [created[4]["id"], created[3]["id"]]
    older = items(client.get(f"/users/u1/reports?before={listed[-1]['created_at']}", headers=headers))
    assert [r["id"] for r in older] == [c["id"] for c in reversed(created[:3])]
    one = body(client.get(f"/users/u1/reports/{created[0]['id']}", headers=headers))
    assert one["metrics"] and "inputs" not in one and one["trigger"] == "manual"
    # RP-01: the names the snapshot knew, and paging to its neighbours (only visible ones)
    assert {v["_id"]: v["title"] for v in one["values"]} == {"v0": "Value 0", "v1": "Value 1"}
    assert {g["_id"]: g["title"] for g in one["goals"]} == {"g0": "Goal 0", "g1": "Goal 1"}
    assert one["previous"] is None and one["next"]["id"] == created[1]["id"]
    assert set(one["next"]) == {"id", "created_at", "trigger", "alignment", "algorithm_version"}
    middle = body(client.get(f"/users/u1/reports/{created[2]['id']}", headers=headers))
    assert middle["previous"]["id"] == created[1]["id"] and middle["next"]["id"] == created[3]["id"]
    assert client.get("/users/u1/reports/nope", headers=headers).status_code == 404
    theirs = store.create_snapshot(db, "u2", dt.date(2024, 5, 5))           # someone else's id → 404, not 403
    assert client.get(f"/users/u1/reports/{theirs['_id']}", headers=headers).status_code == 404
    db.reports.update_one({"_id": created[1]["id"]}, {"$set": {"hidden_at": dt.datetime(2024, 5, 6)}})
    assert client.get(f"/users/u1/reports/{created[1]['id']}", headers=headers).status_code == 404
    assert body(client.get(f"/users/u1/reports/{created[0]['id']}", headers=headers))["next"]["id"] == created[2]["id"]
    assert body(client.get("/users/u1/reports?before=yesterday", headers=headers))["code"] == "INVALID_DATE"
    assert client.get("/users/u2/reports", headers=headers).status_code == 403


def test_five_snapshots_per_day(db, user, headers):
    from app_factory import create_app
    limited = create_app({"RATELIMIT_ENABLED": True, "TESTING": True}).test_client()
    statuses = [limited.post("/users/u1/reports", headers=headers).status_code for _ in range(6)]
    assert 429 not in statuses[:5] and statuses[5] == 429


def test_packed_logs_round_trip():
    start, today = dt.date(2024, 5, 1), dt.date(2024, 5, 5)
    logs = [{"action_id": "a", "occurrence_date": "2024-05-01", "status": "done"},
            {"action_id": "a", "occurrence_date": "2024-05-05", "status": "skipped"},
            {"action_id": "b", "occurrence_date": "2024-05-03", "status": "done"},
            {"action_id": "b", "occurrence_date": "2024-04-01", "status": "done"}]          # outside: dropped
    packed = store.pack_logs(logs, start, today)
    assert packed == {"from": "2024-05-01", "days": {"a": "d...s", "b": "..d.."}}
    assert store.unpack_logs(packed) == logs[:3]
