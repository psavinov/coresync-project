"""Check-ins: action_logs repository (I-02.01) and API (I-02.02)."""
import datetime

import pytest
from freezegun import freeze_time
from pymongo.errors import DuplicateKeyError

from helpers import action_doc, body
from util.action_logs import delete_check_in, list_logs, record_check_in

ONE_OFF = action_doc(_id="a1", start_date=datetime.datetime(2024, 5, 10, 9), end_date=datetime.datetime(2024, 5, 10, 10))
WEEKLY = action_doc(_id="a2", repeat=True, repeat_rule="weekly", start_date=datetime.datetime(2024, 5, 1, 8),
                    end_date=datetime.datetime(2024, 6, 30, 9))


# ------------------------------------------------------------ repository (I-02.01)

def test_a_second_check_in_for_the_same_occurrence_updates_it(db):
    log, created = record_check_in(db, "u1", ONE_OFF, "2024-05-10", "skipped")
    assert created and log["status"] == "skipped" and log["goal_id"] == "g1" and log["value_id"] == "v1"
    again, created = record_check_in(db, "u1", ONE_OFF, "2024-05-10", "done", "Felt great")
    assert not created and again["_id"] == log["_id"]
    assert again["status"] == "done" and again["note"] == "Felt great" and again["created_at"] == log["created_at"]
    assert db.action_logs.count_documents({}) == 1


def test_the_unique_index_rejects_duplicates(db):
    record_check_in(db, "u1", ONE_OFF, "2024-05-10", "done")
    with pytest.raises(DuplicateKeyError):
        db.action_logs.insert_one({"_id": "x", "user_id": "u1", "action_id": "a1", "occurrence_date": "2024-05-10"})


def test_list_and_delete(db):
    for day in ("2024-05-01", "2024-05-08", "2024-05-15"):
        record_check_in(db, "u1", WEEKLY, day, "done")
    record_check_in(db, "u2", {**WEEKLY, "_id": "other"}, "2024-05-08", "done")
    assert [log["occurrence_date"] for log in list_logs(db, "u1", "2024-05-02", "2024-05-15")] == ["2024-05-08", "2024-05-15"]
    assert len(list_logs(db, "u1")) == 3
    assert delete_check_in(db, "u1", "a2", "2024-05-08") is True
    assert delete_check_in(db, "u1", "a2", "2024-05-08") is False


def test_status_and_note_are_validated(db):
    from pydantic import ValidationError
    with pytest.raises(ValidationError):
        record_check_in(db, "u1", ONE_OFF, "2024-05-10", "maybe")
    with pytest.raises(ValidationError):
        record_check_in(db, "u1", ONE_OFF, "2024-05-10", "done", "x" * 281)


# ------------------------------------------------------------------ API (I-02.02)

@pytest.fixture
def actions(db):
    db.actions.insert_many([dict(ONE_OFF), dict(WEEKLY), action_doc("u2", "a9")])


@freeze_time("2024-05-20 12:00:00")
def test_check_in_creates_then_updates_and_is_tracked(client, db, headers, actions):
    resp = client.post("/users/u1/actions/a2/logs", headers=headers, json={"date": "2024-05-15", "status": "done", "note": "Nice"})
    assert resp.status_code == 201
    assert body(resp)["status"] == "done" and body(resp)["occurrence_date"] == "2024-05-15"
    again = client.post("/users/u1/actions/a2/logs", headers=headers, json={"date": "2024-05-15", "status": "skipped"})
    assert again.status_code == 200 and body(again)["status"] == "skipped"
    assert db.action_logs.count_documents({}) == 1
    events = list(db.events.find({"name": "check_in_recorded"}))
    assert [e["props"]["status"] for e in events] == ["done", "skipped"]


@freeze_time("2024-05-20 12:00:00")
def test_only_expected_occurrences_up_to_today(client, headers, actions):
    off = client.post("/users/u1/actions/a2/logs", headers=headers, json={"date": "2024-05-16", "status": "done"})
    assert off.status_code == 400 and body(off)["code"] == "NOT_AN_OCCURRENCE"
    future = client.post("/users/u1/actions/a2/logs", headers=headers, json={"date": "2024-05-22", "status": "done"})
    assert future.status_code == 400 and body(future)["code"] == "FUTURE_OCCURRENCE"
    bad = client.post("/users/u1/actions/a2/logs", headers=headers, json={"date": "15/05/2024", "status": "done"})
    assert bad.status_code == 400 and body(bad)["code"] == "INVALID_DATE"
    status = client.post("/users/u1/actions/a2/logs", headers=headers, json={"date": "2024-05-15", "status": "maybe"})
    assert status.status_code == 400 and body(status)["code"] == "VALIDATION_ERROR"
    one_off = client.post("/users/u1/actions/a1/logs", headers=headers, json={"date": "2024-05-10", "status": "done"})
    assert one_off.status_code == 201
    assert client.post("/users/u1/actions/a1/logs", headers=headers, json={"date": "2024-05-11", "status": "done"}).status_code == 400


@freeze_time("2024-05-20 12:00:00")
def test_undo_removes_the_log(client, db, headers, actions):
    client.post("/users/u1/actions/a2/logs", headers=headers, json={"date": "2024-05-15", "status": "done"})
    resp = client.delete("/users/u1/actions/a2/logs/2024-05-15", headers=headers)
    assert resp.status_code == 200 and body(resp)["deleted"] is True
    assert db.action_logs.count_documents({}) == 0
    assert client.delete("/users/u1/actions/a2/logs/2024-05-15", headers=headers).status_code == 404


@freeze_time("2024-05-20 12:00:00")
def test_list_logs_by_range(client, headers, actions):
    for day in ("2024-05-01", "2024-05-08", "2024-05-15"):
        client.post("/users/u1/actions/a2/logs", headers=headers, json={"date": day, "status": "done"})
    resp = client.get("/users/u1/action-logs?from=2024-05-05&to=2024-05-20", headers=headers)
    assert [log["occurrence_date"] for log in body(resp)] == ["2024-05-08", "2024-05-15"]
    assert body(client.get("/users/u1/action-logs?from=nope", headers=headers))["code"] == "INVALID_DATE"


@freeze_time("2024-05-20 12:00:00")
def test_other_users_and_archived_actions_are_404(client, db, headers, actions, other_user):
    assert client.post("/users/u1/actions/a9/logs", headers=headers, json={"date": "2024-05-10", "status": "done"}).status_code == 404
    assert client.post("/users/u2/actions/a9/logs", headers=headers, json={"date": "2024-05-10", "status": "done"}).status_code == 403
    db.actions.update_one({"_id": "a2"}, {"$set": {"archived_at": datetime.datetime(2024, 5, 19)}})
    assert client.post("/users/u1/actions/a2/logs", headers=headers, json={"date": "2024-05-15", "status": "done"}).status_code == 404
    assert client.get("/users/u2/action-logs", headers=headers).status_code == 403
    assert client.post("/users/u1/actions/a1/logs", json={"date": "2024-05-10", "status": "done"}).status_code == 401


@freeze_time("2024-05-15 12:00:00")
def test_checked_in_occurrences_leave_the_due_list(client, headers, actions):
    due = lambda: [a["_id"] for a in body(client.get("/users/u1/notifications", headers=headers))]  # noqa: E731
    assert "a2" in due()
    client.post("/users/u1/actions/a2/logs", headers=headers, json={"date": "2024-05-15", "status": "skipped"})
    assert "a2" not in due()
    client.delete("/users/u1/actions/a2/logs/2024-05-15", headers=headers)
    assert "a2" in due()


@freeze_time("2024-05-20 12:00:00")
def test_follow_through_per_value_over_the_last_week(client, db, headers):
    daily = action_doc(_id="d", repeat=True, repeat_rule="daily", start_date=datetime.datetime(2024, 5, 1, 8), end_date=None)
    db.actions.insert_many([daily, dict(WEEKLY)])          # weekly a2: Wednesdays (May 15 in the window)
    for day in ("2024-05-14", "2024-05-15", "2024-05-20"):
        client.post("/users/u1/actions/d/logs", headers=headers, json={"date": day, "status": "done"})
    client.post("/users/u1/actions/a2/logs", headers=headers, json={"date": "2024-05-15", "status": "skipped"})
    client.post("/users/u1/actions/d/logs", headers=headers, json={"date": "2024-05-10", "status": "done"})  # too old
    data = body(client.get("/users/u1/follow-through", headers=headers))
    assert data["from"] == "2024-05-14" and data["to"] == "2024-05-20"
    assert data["values"]["v1"] == {"expected": 8, "done": 3, "skipped": 1}
    assert data["total"] == data["values"]["v1"]
    assert body(client.get("/users/u1/follow-through?days=28", headers=headers))["values"]["v1"]["done"] == 4
    assert body(client.get("/users/u1/follow-through?days=3", headers=headers))["code"] == "VALIDATION_ERROR"
    assert body(client.get("/users/u1/follow-through?days=x", headers=headers))["code"] == "VALIDATION_ERROR"
