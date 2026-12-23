"""Weekly review (I-02.22): missed occurrences and the `review` snapshot."""
import datetime as dt

from freezegun import freeze_time

from helpers import action_doc, body, goal_doc, value_doc


def seed(db):
    db.values.insert_one(value_doc())
    db.goals.insert_many([goal_doc(), goal_doc(_id="g2", title="Second"), goal_doc(_id="g3", title="Third"),
                          goal_doc(_id="g4", title="Fourth")])
    db.actions.insert_many([
        action_doc(_id="a1", summary="Walk", repeat=True, repeat_rule="daily",
                   start_date=dt.datetime(2024, 5, 1, 8), end_date=None),
        action_doc(_id="a2", summary="Call", start_date=dt.datetime(2024, 5, 8, 9), end_date=dt.datetime(2024, 5, 8, 10)),
        action_doc(_id="a3", summary="Archived", repeat=True, repeat_rule="daily", start_date=dt.datetime(2024, 5, 1, 8),
                   end_date=None, archived_at=dt.datetime(2024, 5, 2)),
    ])
    db.action_logs.insert_many([
        {"_id": "l1", "user_id": "u1", "action_id": "a1", "goal_id": "g1", "value_id": "v1",
         "occurrence_date": "2024-05-08", "status": "done"},
        {"_id": "l2", "user_id": "u1", "action_id": "a1", "goal_id": "g1", "value_id": "v1",
         "occurrence_date": "2024-05-09", "status": "skipped"},
    ])


@freeze_time("2024-05-10 12:00:00")
def test_missed_occurrences_last_days_without_check_ins(client, db, headers):
    seed(db)
    missed = body(client.get("/users/u1/missed-occurrences?days=3", headers=headers))
    # 7, 8, 9 May: a1 was checked in on the 8th and 9th; a2 was due on the 8th; today and archived actions don't count
    assert [(m["action_id"], m["date"]) for m in missed] == [("a1", "2024-05-07"), ("a2", "2024-05-08")]
    assert missed[0]["summary"] == "Walk" and missed[0]["goal_id"] == "g1"
    # I-04.29: what "Catch up" on Today needs to move a one-off
    assert missed[0]["repeat"] is True and missed[1]["repeat"] is False
    assert missed[1]["start_date"] == "2024-05-08T09:00:00" and missed[1]["duration_minutes"] == 60
    assert len(body(client.get("/users/u1/missed-occurrences", headers=headers))) == 6   # default 7 days, 3–9 May: a1 on 5 unlogged days + a2
    assert body(client.get("/users/u1/missed-occurrences?days=30", headers=headers))["code"] == "VALIDATION_ERROR"
    assert client.get("/users/u2/missed-occurrences", headers=headers).status_code == 403


@freeze_time("2024-05-10 12:00:00")
def test_finishing_the_review_creates_a_review_snapshot_with_focus(client, db, headers):
    seed(db)
    resp = client.post("/users/u1/reports", headers=headers, json={"trigger": "review", "focus_goal_ids": ["g2", "g1"]})
    assert resp.status_code == 201 and body(resp)["trigger"] == "review"
    stored = db.reports.find_one({"_id": body(resp)["id"]})
    assert stored["review"] == {"focus_goal_ids": ["g2", "g1"]}
    assert db.notifications.count_documents({"user_id": "u1"}) == 0            # the user asked for it: no "ready" note


@freeze_time("2024-05-10 12:00:00")
def test_a_moved_one_off_is_due_on_its_new_day_and_not_missed(client, db, headers):
    seed(db)
    assert client.patch("/users/u1/actions/a2", headers=headers, json={
        "start_date": "2024-05-10T09:00:00", "end_date": None, "duration_minutes": 60}).status_code == 200
    assert "a2" not in {m["action_id"] for m in body(client.get("/users/u1/missed-occurrences", headers=headers))}
    assert "a2" in {a["_id"] for a in body(client.get("/users/u1/actions/due-today", headers=headers))}


def test_review_snapshot_validation(client, db, headers):
    seed(db)
    post = lambda payload: client.post("/users/u1/reports", headers=headers, json=payload)  # noqa: E731
    assert post({"trigger": "weekly"}).status_code == 400
    assert post({"trigger": "review", "focus_goal_ids": ["g1", "g2", "g3", "g4"]}).status_code == 400
    assert post({"trigger": "review", "focus_goal_ids": ["nope"]}).status_code == 404
    assert post({"trigger": "review"}).status_code == 201                         # skipping the pick is fine
    assert client.post("/users/u1/reports", headers=headers).status_code == 201   # manual, no body
