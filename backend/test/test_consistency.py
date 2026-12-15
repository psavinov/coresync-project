"""BR-03: cross-collection consistency checks."""
from unittest import mock

from conftest import insert_user
from jobs import maintenance
from util.consistency import run_checks


def healthy(db):
    insert_user(db, "u1", "a@example.com")
    db.profiles.insert_one({"_id": "u1", "handle_lc": "u1"})
    db.values.insert_one({"_id": "v1", "user_id": "u1"})
    db.goals.insert_one({"_id": "g1", "user_id": "u1", "value_id": "v1"})
    db.goals.insert_one({"_id": "g2", "user_id": "u1", "value_id": "v1", "parent_goal_id": "g1"})
    db.actions.insert_one({"_id": "a1", "user_id": "u1", "goal_id": "g2", "value_id": "v1"})
    db.action_logs.insert_one({"_id": "l1", "user_id": "u1", "action_id": "a1", "goal_id": "g2", "value_id": "v1"})


def test_a_consistent_database_reports_nothing(db):
    healthy(db)
    assert run_checks(db) == {}


def test_broken_references_are_counted_with_ids_only(db):
    healthy(db)
    db.values.delete_one({"_id": "v1"})
    db.goals.delete_one({"_id": "g1"})
    db.notifications.insert_one({"_id": "n1", "user_id": "gone"})
    db.profiles.insert_one({"_id": "gone", "handle_lc": "gone"})
    insert_user(db, "u2", "B@Example.com")
    insert_user(db, "u3", "b@example.com")
    db.profiles.insert_many([{"_id": "u2", "handle_lc": "u2"}, {"_id": "u3", "handle_lc": "u3"}])
    insert_user(db, "u4", "c@example.com")          # no profile yet: fine, profiles are created on first read
    found = run_checks(db)
    assert {k: v["count"] for k, v in found.items()} == {
        "goals.value_id": 1, "goals.parent_goal_id": 1, "actions.value_id": 1, "notifications.user_id": 1,
        "profiles._id": 1, "users.email_normalised": 1, "users.email_unique": 2}
    assert found["notifications.user_id"]["sample"] == ["n1"]
    assert found["users.email_unique"]["sample"] == ["u2", "u3"]


def test_the_nightly_job_records_a_finding_as_an_error_group(db):
    healthy(db)
    with mock.patch.object(maintenance, "_db", return_value=db), \
            mock.patch("util.error_tracking.capture_exception") as capture:
        assert maintenance.check_consistency.fn() == {}
        capture.assert_not_called()
        db.values.delete_one({"_id": "v1"})
        assert maintenance.check_consistency.fn() == {"goals.value_id": 2, "actions.value_id": 1}
    exc = capture.call_args.args[0]
    assert isinstance(exc, maintenance.DataConsistencyError) and "goals.value_id: 2" in str(exc)
