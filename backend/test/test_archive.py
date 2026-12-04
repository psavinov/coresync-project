"""Archive and restore values and goals (I-04.05)."""
import datetime

from freezegun import freeze_time

from helpers import action_doc, body, goal_doc, value_doc, items
from util.archive import purge_archived


def ids(resp):
    return sorted(item["_id"] for item in items(resp))


def seed(db):
    """v1 → g1 → g2 (child), g3 (another goal of v1); v2 → g4. Actions on g1, g2 and g4."""
    db.values.insert_many([value_doc(), value_doc(_id="v2", title="Health")])
    db.goals.insert_many([
        goal_doc(), goal_doc(_id="g2", parent_goal_id="g1"), goal_doc(_id="g3"), goal_doc(_id="g4", value_id="v2"),
    ])
    db.actions.insert_many([
        action_doc(), action_doc(_id="a2", goal_id="g2"), action_doc(_id="a4", goal_id="g4", value_id="v2"),
    ])


def test_archiving_a_value_hides_it_with_its_goals_and_actions(client, db, headers):
    seed(db)
    resp = client.post("/users/u1/values/v1/archive", headers=headers)
    assert resp.status_code == 200 and body(resp)["archived_at"] is not None

    assert ids(client.get("/users/u1/values", headers=headers)) == ["v2"]
    assert ids(client.get("/users/u1/goals", headers=headers)) == ["g4"]
    assert ids(client.get("/users/u1/actions", headers=headers)) == ["a4"]
    # ?archived=true includes them (e.g. for an "Archived" screen)
    assert ids(client.get("/users/u1/values?archived=true", headers=headers)) == ["v1", "v2"]
    assert ids(client.get("/users/u1/goals?archived=true", headers=headers)) == ["g1", "g2", "g3", "g4"]
    assert ids(client.get("/users/u1/actions?archived=true", headers=headers)) == ["a1", "a2", "a4"]


def test_restoring_a_value_brings_everything_back(client, db, headers):
    seed(db)
    client.post("/users/u1/values/v1/archive", headers=headers)
    resp = client.post("/users/u1/values/v1/restore", headers=headers)
    assert resp.status_code == 200 and body(resp)["archived_at"] is None
    assert ids(client.get("/users/u1/goals", headers=headers)) == ["g1", "g2", "g3", "g4"]
    assert ids(client.get("/users/u1/actions", headers=headers)) == ["a1", "a2", "a4"]
    assert db.goals.count_documents({"archive_group": {"$exists": True}}) == 0


def test_archiving_a_goal_takes_its_children_and_actions(client, db, headers):
    seed(db)
    assert client.post("/users/u1/goals/g1/archive", headers=headers).status_code == 200
    assert ids(client.get("/users/u1/goals", headers=headers)) == ["g3", "g4"]
    assert ids(client.get("/users/u1/actions", headers=headers)) == ["a4"]
    assert ids(client.get("/users/u1/values", headers=headers)) == ["v1", "v2"]

    assert client.post("/users/u1/goals/g1/restore", headers=headers).status_code == 200
    assert ids(client.get("/users/u1/goals", headers=headers)) == ["g1", "g2", "g3", "g4"]


def test_a_goal_archived_on_its_own_stays_archived_when_its_value_is_restored(client, db, headers):
    seed(db)
    client.post("/users/u1/goals/g3/archive", headers=headers)
    client.post("/users/u1/values/v1/archive", headers=headers)
    client.post("/users/u1/values/v1/restore", headers=headers)
    assert ids(client.get("/users/u1/goals", headers=headers)) == ["g1", "g2", "g4"]


def test_restore_rules_for_goals(client, db, headers):
    seed(db)
    client.post("/users/u1/values/v1/archive", headers=headers)
    # g1 went with its value: restore the value instead
    assert client.post("/users/u1/goals/g1/restore", headers=headers).status_code == 409
    client.post("/users/u1/values/v1/restore", headers=headers)

    client.post("/users/u1/goals/g2/archive", headers=headers)
    client.post("/users/u1/goals/g1/archive", headers=headers)
    resp = client.post("/users/u1/goals/g2/restore", headers=headers)
    assert resp.status_code == 409 and "parent goal" in body(resp)["message"]

    client.post("/users/u1/goals/g3/archive", headers=headers)
    client.post("/users/u1/values/v1/archive", headers=headers)
    resp = client.post("/users/u1/goals/g3/restore", headers=headers)
    assert resp.status_code == 409 and "value" in body(resp)["message"]


def test_archive_and_restore_are_idempotent_and_scoped_to_the_user(client, db, headers, other_user):
    seed(db)
    first = body(client.post("/users/u1/values/v1/archive", headers=headers))["archived_at"]
    assert body(client.post("/users/u1/values/v1/archive", headers=headers))["archived_at"] == first
    assert client.post("/users/u1/values/v2/restore", headers=headers).status_code == 200   # not archived: no-op
    assert client.post("/users/u1/values/nope/archive", headers=headers).status_code == 404
    assert client.post("/users/u1/goals/nope/restore", headers=headers).status_code == 404
    assert client.post("/users/u2/values/v1/archive", headers=headers).status_code == 403
    assert client.post("/users/u1/values/v1/archive").status_code == 401


def test_archived_title_is_free_and_restoring_a_clash_is_refused(client, db, headers):
    seed(db)
    client.post("/users/u1/values/v1/archive", headers=headers)
    new = {"title": "family", "weight": 3, "color": "#00ff00", "custom": True}
    assert client.post("/users/u1/values", headers=headers, json=new).status_code == 200
    resp = client.post("/users/u1/values/v1/restore", headers=headers)
    assert resp.status_code == 409 and "Rename it first" in body(resp)["message"]


def test_nothing_new_under_archived_items(client, db, headers):
    seed(db)
    client.post("/users/u1/goals/g1/archive", headers=headers)
    goal = {"title": "Sub", "weight": 2, "value_id": "v1", "parent_goal_id": "g1"}
    assert client.post("/users/u1/goals", headers=headers, json=goal).status_code == 404
    action = {"goal_id": "g1", "summary": "x", "type": "min", "repeat": False, "notify": False, "google": False,
              "start_date": "2024-05-10T09:00:00", "end_date": "2024-05-10T10:00:00"}
    assert client.post("/users/u1/actions", headers=headers, json=action).status_code == 404
    client.post("/users/u1/values/v2/archive", headers=headers)
    assert client.post("/users/u1/goals", headers=headers, json={"title": "G", "weight": 2, "value_id": "v2"}).status_code == 404


@freeze_time("2024-05-10 12:00:00")
def test_archived_actions_do_not_notify(client, db, headers):
    seed(db)
    db.actions.update_many({}, {"$set": {"start_date": datetime.datetime(2024, 5, 10, 18),
                                         "end_date": datetime.datetime(2024, 5, 10, 19)}})
    client.post("/users/u1/goals/g1/archive", headers=headers)
    assert sorted(a["_id"] for a in body(client.get("/users/u1/notifications", headers=headers))) == ["a4"]


def test_archived_items_are_not_report_inputs(client, db, headers):
    seed(db)
    before = body(client.get("/users/u1/report", headers=headers))
    client.post("/users/u1/values/v2/archive", headers=headers)
    after = body(client.get("/users/u1/report", headers=headers))
    assert "v2" in before["metrics"]["by_value"] and "v2" not in after["metrics"]["by_value"]


def test_purge_deletes_only_items_archived_over_30_days_ago(client, db, headers):
    seed(db)
    db.reminder_skips.insert_one({"_id": "n1", "user_id": "u1", "action_id": "a1", "mode": 2})
    with freeze_time("2024-01-01"):
        client.post("/users/u1/values/v1/archive", headers=headers)
    with freeze_time("2024-01-25"):
        client.post("/users/u1/goals/g4/archive", headers=headers)
    counts = purge_archived(db, now=datetime.datetime(2024, 2, 5))
    assert counts == {"actions": 2, "goals": 3, "values": 1}
    assert sorted(v["_id"] for v in db.values.find()) == ["v2"]
    assert sorted(g["_id"] for g in db.goals.find()) == ["g4"]          # archived 11 days ago: kept
    assert db.reminder_skips.count_documents({}) == 0
    assert purge_archived(db, now=datetime.datetime(2024, 2, 5)) == {"actions": 0, "goals": 0, "values": 0}



def test_archive_and_restore_one_action(client, db, headers):
    seed(db)
    resp = client.post("/users/u1/actions/a1/archive", headers=headers)
    assert resp.status_code == 200 and body(resp)["archived_at"] is not None
    assert ids(client.get("/users/u1/actions", headers=headers)) == ["a2", "a4"]
    assert client.post("/users/u1/actions/a1/restore", headers=headers).status_code == 200
    assert ids(client.get("/users/u1/actions", headers=headers)) == ["a1", "a2", "a4"]
    assert client.post("/users/u1/actions/nope/archive", headers=headers).status_code == 404


def test_action_restore_refused_while_its_goal_is_archived(client, db, headers):
    seed(db)
    client.post("/users/u1/actions/a1/archive", headers=headers)
    client.post("/users/u1/goals/g1/archive", headers=headers)
    assert client.post("/users/u1/actions/a1/restore", headers=headers).status_code == 409
    client.post("/users/u1/goals/g1/restore", headers=headers)
    assert ids(client.get("/users/u1/actions", headers=headers)) == ["a2", "a4"]   # a1 was archived on its own
    assert client.post("/users/u1/actions/a2/archive", headers=headers).status_code == 200
    client.post("/users/u1/goals/g2/archive", headers=headers)
    client.post("/users/u1/goals/g2/restore", headers=headers)
    assert "a2" not in ids(client.get("/users/u1/actions", headers=headers))
