import datetime

from freezegun import freeze_time

from helpers import action_doc, body

NEW_ACTION = {"goal_id": "g1", "value_id": "v1", "summary": "Run 5k", "type": "min",
              "repeat": True, "repeat_rule": "weekly", "notify": True, "google": False,
              "start_date": "2024-05-01T07:00:00", "end_date": "2024-08-01T08:00:00"}


# --------------------------------------------------------------------- actions

def test_create_action(client, db, headers):
    from helpers import goal_doc
    db.goals.insert_one(goal_doc())
    data = body(client.post("/users/u1/actions", headers=headers, json=dict(NEW_ACTION)))
    stored = db.actions.find_one({"_id": data["_id"]})
    assert stored["user_id"] == "u1"
    assert stored["start_date"] == datetime.datetime(2024, 5, 1, 7)
    assert stored["repeat_rule"] == "weekly"


def test_get_actions(client, db, headers, other_user):
    db.actions.insert_many([action_doc(), action_doc("u2", "a2")])
    data = body(client.get("/users/u1/actions", headers=headers))
    assert [a["_id"] for a in data] == ["a1"]
    assert data[0]["start_date"] == "2024-05-10T09:00:00"


def test_get_actions_empty(client, headers):
    assert body(client.get("/users/u1/actions", headers=headers)) == []


def test_update_action(client, db, headers):
    db.actions.insert_one(action_doc())
    resp = client.patch("/users/u1/actions/a1", headers=headers, json={"summary": "New", "repeat": True, "repeat_rule": "daily"})
    assert resp.status_code == 200
    stored = db.actions.find_one({"_id": "a1"})
    assert stored["summary"] == "New" and stored["repeat"] is True and stored["type"] == "min"


def test_update_missing_action_404(client, headers):
    assert client.patch("/users/u1/actions/nope", headers=headers, json={"summary": "x"}).status_code == 404


def test_delete_action(client, db, headers):
    db.actions.insert_one(action_doc())
    assert body(client.delete("/users/u1/actions/a1", headers=headers))["_id"] == "a1"
    assert db.actions.count_documents({}) == 0


def test_delete_missing_action_404(client, headers):
    assert client.delete("/users/u1/actions/nope", headers=headers).status_code == 404


def test_create_action_rejects_unknown_repeat_rule(client, db, headers):
    from helpers import goal_doc
    db.goals.insert_one(goal_doc())
    assert client.post("/users/u1/actions", headers=headers,
                       json={**NEW_ACTION, "repeat_rule": "fortnightly"}).status_code == 400


def test_create_action_normalises_frontend_rule_spelling(client, db, headers):
    from helpers import goal_doc
    db.goals.insert_one(goal_doc())
    data = body(client.post("/users/u1/actions", headers=headers, json={**NEW_ACTION, "repeat_rule": "biWeekly"}))
    assert data["repeat_rule"] == "bi-weekly"


# ------------------------------------------------- PATCH .../notifications

def _set_mode(client, headers, mode, action_id="a1", user_id="u1"):
    return client.patch(f"/users/u1/actions/{action_id}/notifications", headers=headers,
                        json={"user_id": user_id, "action_id": action_id, "mode": mode})


@freeze_time("2024-05-10 12:00:00")
def test_pause_today_expires_end_of_today(client, db, headers):
    db.actions.insert_one(action_doc(end_date=datetime.datetime(2024, 6, 1, 10)))
    resp = _set_mode(client, headers, 1)
    assert resp.status_code == 200
    stored = db.reminder_skips.find_one({"action_id": "a1"})
    assert stored["mode"] == 1
    assert stored["expire_at"] == datetime.datetime(2024, 5, 10, 23, 59, 59, 999000)  # Mongo stores ms precision


@freeze_time("2024-05-10 12:00:00")
def test_stop_expires_at_action_end_date(client, db, headers):
    db.actions.insert_one(action_doc(end_date=datetime.datetime(2024, 6, 1, 10)))
    _set_mode(client, headers, 2)
    stored = db.reminder_skips.find_one({"action_id": "a1"})
    assert stored["expire_at"] == datetime.datetime(2024, 6, 1, 23, 59, 59, 999000)  # Mongo stores ms precision


@freeze_time("2024-05-10 12:00:00")
def test_changing_mode_twice_updates_same_document(client, db, headers):
    db.actions.insert_one(action_doc(end_date=datetime.datetime(2024, 6, 1, 10)))
    _set_mode(client, headers, 1)
    first_id = db.reminder_skips.find_one({"action_id": "a1"})["_id"]
    assert _set_mode(client, headers, 2).status_code == 200
    docs = list(db.reminder_skips.find({"action_id": "a1"}))
    assert len(docs) == 1 and docs[0]["_id"] == first_id and docs[0]["mode"] == 2


def test_set_mode_for_missing_action_404(client, headers):
    assert _set_mode(client, headers, 1, action_id="nope").status_code == 404


def test_set_mode_for_foreign_action_404(client, db, headers, other_user):
    db.actions.insert_one(action_doc("u2", "a9", end_date=datetime.datetime(2030, 1, 1)))
    assert _set_mode(client, headers, 1, action_id="a9").status_code == 404


def test_set_mode_ignores_body_user_id(client, db, headers, other_user):
    db.actions.insert_one(action_doc(end_date=datetime.datetime(2030, 1, 1)))
    _set_mode(client, headers, 1, user_id="u2")
    assert db.reminder_skips.find_one({"action_id": "a1"})["user_id"] == "u1"


# ----------------------------------------------------- GET /notifications

@freeze_time("2024-05-10 12:00:00")
def test_notifications_one_off_today(client, db, headers):
    db.actions.insert_many([
        action_doc(_id="today", start_date=datetime.datetime(2024, 5, 10, 18), end_date=datetime.datetime(2024, 5, 10, 19)),
        action_doc(_id="tomorrow", start_date=datetime.datetime(2024, 5, 11, 18), end_date=datetime.datetime(2024, 5, 11, 19)),
    ])
    data = body(client.get("/users/u1/notifications", headers=headers))
    assert [a["_id"] for a in data] == ["today"]


@freeze_time("2024-05-10 12:00:00")
def test_notifications_recurring_and_skipped(client, db, headers):
    db.actions.insert_many([
        action_doc(_id="daily", repeat=True, repeat_rule="daily",
                   start_date=datetime.datetime(2024, 5, 1, 8), end_date=datetime.datetime(2024, 6, 1, 8)),
        action_doc(_id="weekly-off", repeat=True, repeat_rule="weekly",
                   start_date=datetime.datetime(2024, 5, 2, 8), end_date=datetime.datetime(2024, 6, 1, 8)),
        action_doc(_id="paused", repeat=True, repeat_rule="daily",
                   start_date=datetime.datetime(2024, 5, 1, 8), end_date=datetime.datetime(2024, 6, 1, 8)),
        action_doc(_id="ended", repeat=True, repeat_rule="daily",
                   start_date=datetime.datetime(2024, 4, 1, 8), end_date=datetime.datetime(2024, 5, 9, 8)),
    ])
    db.reminder_skips.insert_one({"_id": "n1", "user_id": "u1", "action_id": "paused", "mode": 1,
                                 "expire_at": datetime.datetime(2024, 5, 10, 23, 59)})
    data = body(client.get("/users/u1/notifications", headers=headers))
    assert sorted(a["_id"] for a in data) == ["daily"]


@freeze_time("2024-05-10 12:00:00")
def test_notifications_not_leaked_across_users(client, db, headers, other_user):
    db.actions.insert_many([
        action_doc(_id="mine", start_date=datetime.datetime(2024, 5, 10, 18), end_date=datetime.datetime(2024, 5, 10, 19)),
        action_doc("u2", "theirs", start_date=datetime.datetime(2024, 5, 10, 18), end_date=datetime.datetime(2024, 5, 10, 19)),
    ])
    assert [a["_id"] for a in body(client.get("/users/u1/notifications", headers=headers))] == ["mine"]


@freeze_time("2024-05-10 12:00:00")
def test_notifications_empty(client, headers):
    assert body(client.get("/users/u1/notifications", headers=headers)) == []


@freeze_time("2024-05-10 12:00:00")
def test_notifications_survive_bad_rule(client, db, headers):
    db.actions.insert_many([
        action_doc(_id="ok", start_date=datetime.datetime(2024, 5, 10, 18), end_date=datetime.datetime(2024, 5, 10, 19)),
        action_doc(_id="bad", repeat=True, repeat_rule="fortnightly",
                   start_date=datetime.datetime(2024, 5, 1), end_date=datetime.datetime(2024, 6, 1)),
    ])
    resp = client.get("/users/u1/notifications", headers=headers)
    assert resp.status_code == 200 and [a["_id"] for a in body(resp)] == ["ok"]


@freeze_time("2024-05-10 12:00:00")
def test_notifications_one_off_earlier_today_still_listed(client, db, headers):
    db.actions.insert_one(action_doc(_id="morning", start_date=datetime.datetime(2024, 5, 10, 8),
                                     end_date=datetime.datetime(2024, 5, 10, 9)))
    assert [a["_id"] for a in body(client.get("/users/u1/notifications", headers=headers))] == ["morning"]


def test_moving_an_action_to_another_target_level_keeps_its_check_ins(client, db, headers):
    """I-04.13: `type` can change (min | mid | max); logs are keyed by action, so history stays."""
    from helpers import action_doc
    db.actions.insert_one(action_doc(_id="mv1", type="min"))
    db.action_logs.insert_one({"_id": "lmv", "user_id": "u1", "action_id": "mv1", "goal_id": "g1", "value_id": "v1",
                               "occurrence_date": "2024-05-10", "status": "done"})
    resp = client.patch("/users/u1/actions/mv1", headers=headers, json={"type": "max"})
    assert resp.status_code == 200 and resp.get_json()["type"] == "max"
    assert db.actions.find_one({"_id": "mv1"})["type"] == "max"
    assert db.action_logs.count_documents({"action_id": "mv1"}) == 1
    change = db.entity_changes.find_one({"entity_id": "mv1", "field": "type"})
    assert change["old"] == "min" and change["new"] == "max"
    assert client.patch("/users/u1/actions/mv1", headers=headers, json={"type": "huge"}).status_code == 400
    assert client.patch("/users/u1/actions/mv1", headers=headers, json={"type": None}).status_code == 400
