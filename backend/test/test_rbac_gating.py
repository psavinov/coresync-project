"""Tier rules on existing features (I-07.07): `values.max` on create/restore, the retired Google export."""
import datetime

import pytest

from helpers import body, goal_doc, value_doc
from rbac import seed, service
from rbac.assignments import grant

NEW_ACTION = {"goal_id": "g1", "value_id": "v1", "summary": "Run 5k", "type": "min", "repeat": False,
              "notify": False, "google": True, "start_date": "2024-05-01T07:00:00"}


def _value(title):
    return {"title": title, "custom": True, "weight": 3, "color": "#00ff00"}


@pytest.fixture(autouse=True)
def roles(db):
    service.CACHE.clear()
    seed.seed(db)                                          # migration 0031 already ran; idempotent
    yield
    service.CACHE.clear()


def _fill(db, n, archived=0):
    db.values.insert_many([value_doc(_id=f"v{i}", title=f"Value {i}") for i in range(n)])
    if archived:
        db.values.insert_many([value_doc(_id=f"a{i}", title=f"Old {i}", archived_at=datetime.datetime(2024, 1, 1))
                               for i in range(archived)])


def test_free_user_creating_an_11th_value_gets_limit_reached(client, db, headers):
    _fill(db, 10, archived=3)                              # archived values don't count
    res = client.post("/users/u1/values", headers=headers, json=_value("Eleventh"))
    assert res.status_code == 403
    data = res.get_json()
    assert (data["code"], data["feature"], data["limit"], data["resets_at"]) == ("LIMIT_REACHED", "values.max", 10, None)
    assert db.values.count_documents({"title": "Eleventh"}) == 0


def test_tenth_value_is_allowed_and_existing_values_stay_editable(client, db, headers):
    _fill(db, 9)
    assert client.post("/users/u1/values", headers=headers, json=_value("Tenth")).status_code == 200
    assert client.patch("/users/u1/values/v1", headers=headers, json={"title": "Renamed"}).status_code == 200


def test_over_the_limit_after_a_downgrade_keeps_values_editable(client, db, headers):
    _fill(db, 12)
    assert client.patch("/users/u1/values/v3", headers=headers, json={"title": "Still mine"}).status_code == 200
    assert client.post("/users/u1/values/v3/archive", headers=headers).status_code == 200
    assert client.post("/users/u1/values", headers=headers, json=_value("New")).status_code == 403


def test_restore_counts_against_the_limit(client, db, headers):
    _fill(db, 10, archived=1)
    res = client.post("/users/u1/values/a0/restore", headers=headers)
    assert res.status_code == 403 and res.get_json()["code"] == "LIMIT_REACHED"
    assert db.values.find_one({"_id": "a0"})["archived_at"] is not None


def test_paid_tier_has_a_higher_limit(client, db, user, headers):
    _fill(db, 10)
    grant(db, user["_id"], "advanced", granted_by="t")
    assert client.post("/users/u1/values", headers=headers, json=_value("Eleventh")).status_code == 200


def test_google_export_is_gone_but_old_clients_still_work(client, db, headers):
    """I-15.15: `google` in a create body is ignored, not refused."""
    db.goals.insert_one(goal_doc())
    res = client.post("/users/u1/actions", headers=headers, json=NEW_ACTION)
    assert res.status_code == 200 and "google" not in body(res)
    batch = client.post("/users/u1/actions/batch", headers=headers, json={"actions": [NEW_ACTION]})
    assert batch.status_code == 200
    assert db.actions.count_documents({"google": {"$exists": True}}) == 0


def test_migration_0069_retires_the_feature_and_the_flag(db):
    from importlib import import_module
    migration = import_module("migrations.versions.0069_retire_google_export")
    features = {**db.roles.find_one({"_id": "free"})["features"], "actions.google_calendar": {"enabled": True}}
    db.roles.update_one({"_id": "free"}, {"$set": {"features": features, "updated_by": "admin1"}})   # admin-edited role
    db.actions.insert_one({"_id": "old", "user_id": "u1", "google": True})
    for _ in range(2):
        migration.up(db)
        assert "actions.google_calendar" not in db.roles.find_one({"_id": "free"})["features"]
        assert "google" not in db.actions.find_one({"_id": "old"})
    migration.down(db)
