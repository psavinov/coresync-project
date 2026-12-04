"""Rename `notifications` → `reminder_skips` (I-08.01): migration and the compatibility read."""
import datetime
import importlib

import mongomock
from freezegun import freeze_time

from helpers import action_doc, body

m = importlib.import_module("migrations.versions.0015_rename_reminder_skips")
FUTURE = datetime.datetime(2099, 1, 1)


def fresh_db():
    return mongomock.MongoClient().get_database("rename")


def test_up_renames_and_keeps_documents_and_ttl():
    db = fresh_db()
    db.notifications.create_index([("expire_at", 1)], expireAfterSeconds=0, name="ttl_expire_at")
    db.notifications.insert_one({"_id": "n1", "user_id": "u1", "action_id": "a1", "mode": 2, "expire_at": FUTURE})
    m.up(db)
    assert "notifications" not in db.list_collection_names()
    assert db.reminder_skips.find_one({"_id": "n1"})["mode"] == 2
    assert db.reminder_skips.index_information()["ttl_expire_at"]["expireAfterSeconds"] == 0
    m.up(db)                                    # idempotent
    assert db.reminder_skips.count_documents({}) == 1


def test_up_merges_when_both_exist_and_down_reverts():
    db = fresh_db()
    db.reminder_skips.insert_one({"_id": "new", "user_id": "u1", "action_id": "a1", "mode": 1, "expire_at": FUTURE})
    db.notifications.insert_many([
        {"_id": "old-dup", "user_id": "u1", "action_id": "a1", "mode": 2, "expire_at": FUTURE},   # newer name wins
        {"_id": "old", "user_id": "u1", "action_id": "a2", "mode": 2, "expire_at": FUTURE},
    ])
    m.up(db)
    assert sorted(d["_id"] for d in db.reminder_skips.find()) == ["new", "old"]
    assert "notifications" not in db.list_collection_names()
    m.down(db)
    assert db.notifications.count_documents({}) == 2 and "reminder_skips" not in db.list_collection_names()


@freeze_time("2024-05-15 12:00:00")
def test_skips_left_under_the_old_name_still_hide_reminders_and_are_cleaned_up(client, db, headers, monkeypatch):
    from util import reminder_skips
    monkeypatch.setattr(reminder_skips, "READ_LEGACY", True)       # the window is closed since I-08.02
    db.actions.insert_one(action_doc(_id="a1", start_date=datetime.datetime(2024, 5, 15, 9),
                                     end_date=datetime.datetime(2024, 5, 15, 10)))
    due = lambda: [a["_id"] for a in body(client.get("/users/u1/notifications", headers=headers))]  # noqa: E731
    assert due() == ["a1"]
    db.notifications.insert_one({"_id": "n1", "user_id": "u1", "action_id": "a1", "mode": 1, "expire_at": FUTURE})
    assert due() == []                                   # written by an old replica during the deploy
    client.delete("/users/u1/actions/a1", headers=headers)
    assert db.notifications.count_documents({}) == 0


@freeze_time("2024-05-15 12:00:00")
def test_new_skips_are_written_to_reminder_skips(client, db, headers):
    db.actions.insert_one(action_doc(_id="a1"))
    assert client.patch("/users/u1/actions/a1/notifications", headers=headers, json={"mode": 1}).status_code == 200
    assert db.reminder_skips.count_documents({"action_id": "a1"}) == 1
    assert db.notifications.count_documents({}) == 0


# ------------------------------------------------------- due-today rename (I-08.06)

@freeze_time("2024-05-15 12:00:00")
def test_due_today_and_the_deprecated_alias_return_the_same_data(client, db, headers):
    db.actions.insert_many([action_doc(_id="a1", start_date=datetime.datetime(2024, 5, 15, 9)),
                            action_doc(_id="a2", start_date=datetime.datetime(2024, 5, 16, 9))])
    new = client.get("/users/u1/actions/due-today", headers=headers)
    old = client.get("/users/u1/notifications", headers=headers)
    assert new.status_code == old.status_code == 200
    assert body(new) == body(old) and [a["_id"] for a in body(new)] == ["a1"]
    assert new.headers.get("Deprecation") != "true"      # (old paths carry the I-15.01 date-form header)
    assert old.headers["Deprecation"] == "true" and "/users/u1/actions/due-today" in old.headers["Link"]
    assert client.get("/users/u1/actions/due-today").status_code == 401
