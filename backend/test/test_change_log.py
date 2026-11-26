"""Change log of user edits (I-02.23)."""
from helpers import action_doc, goal_doc, value_doc
from util.change_log import history, record_changes


def fields(db, entity_type, entity_id):
    return [(e["field"], e["old"], e["new"]) for e in history(db, "u1", entity_type, entity_id)]


def test_each_changed_field_is_one_entry_and_unchanged_fields_are_skipped(client, db, headers):
    db.values.insert_one(value_doc())          # weight 3, color #ff0000, title Family
    resp = client.patch("/users/u1/values/v1", headers=headers, json={"weight": 5, "color": "#ff0000", "title": "Family"})
    assert resp.status_code == 200 and resp.get_json()["weight"] == 5
    assert fields(db, "value", "v1") == [("weight", 3, 5)]
    client.patch("/users/u1/values/v1", headers=headers, json={"title": "Family life"})
    assert fields(db, "value", "v1")[-1] == ("title", "Family", "Family life")


def test_goal_and_action_updates_are_logged(client, db, headers):
    db.values.insert_one(value_doc())
    db.goals.insert_one(goal_doc())
    db.actions.insert_one(action_doc())
    client.patch("/users/u1/goals/g1", headers=headers, json={"achieved": True, "weight": 4})
    assert sorted(fields(db, "goal", "g1")) == [("achieved", False, True), ("weight", 3, 4)]
    client.patch("/users/u1/actions/a1", headers=headers, json={"summary": "Do it twice"})
    assert fields(db, "action", "a1") == [("summary", "Do it", "Do it twice")]


def test_deletes_archives_and_restores_are_logged(client, db, headers):
    db.values.insert_many([value_doc(), value_doc(_id="v2", title="Health")])
    db.goals.insert_one(goal_doc())
    db.actions.insert_one(action_doc())
    client.post("/users/u1/goals/g1/archive", headers=headers)
    client.post("/users/u1/goals/g1/restore", headers=headers)
    client.post("/users/u1/actions/a1/archive", headers=headers)
    client.delete("/users/u1/values/v2", headers=headers)
    assert [f for f, _, _ in fields(db, "goal", "g1")] == ["archived", "restored"]
    assert [f for f, _, _ in fields(db, "action", "a1")] == ["archived"]
    assert [f for f, _, _ in fields(db, "value", "v2")] == ["deleted"]


def test_history_is_per_user_and_ignores_bookkeeping_fields(db):
    record_changes(db, "u1", "value", "v1", {"weight": 1}, {"weight": 2, "last_modified_date": "now"})
    record_changes(db, "u2", "value", "v9", {"weight": 1}, {"weight": 3})
    assert [(e["field"], e["new"]) for e in history(db, "u1")] == [("weight", 2)]
    assert record_changes(db, "u1", "value", "v1", {"weight": 2}, {"weight": 2}) == 0


def test_entries_expire_after_a_year(db):
    info = db.entity_changes.index_information()["ttl_entity_changes"]
    assert info["expireAfterSeconds"] == 365 * 24 * 3600
