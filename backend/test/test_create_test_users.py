"""testplans/test-users/create_test_users.py: N local test users with sample data."""
import importlib.util
from pathlib import Path

import pytest

from util.passwords import verify_password

SCRIPT = Path(__file__).resolve().parents[2] / "testplans" / "test-users" / "create_test_users.py"
spec = importlib.util.spec_from_file_location("create_test_users", SCRIPT)
seeder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(seeder)


def run(db, *argv):
    return seeder.run(db, seeder.parse(argv))


@pytest.fixture(autouse=True)
def context(app_ctx):
    yield


def test_creates_verified_users_with_data_and_plans(db, capsys):
    assert run(db, "-n", "2", "--plan", "mixed", "--password", "pw-for-tests") == 0
    users = list(db.users.find().sort("email", 1))
    assert [u["email"] for u in users] == ["tester1@example.com", "tester2@example.com"]
    assert all(u["email_verified"] and u["test_user"] and verify_password("pw-for-tests", u["password"]) for u in users)
    assert [r["user_id"] for r in db.role_assignments.find({"role": "premium", "active": True})] == [users[0]["_id"]]
    for user in users:
        mine = {"user_id": user["_id"]}
        assert 3 <= db["values"].count_documents(mine) <= 5
        goals = {g["_id"]: g["value_id"] for g in db.goals.find(mine)}
        actions = {a["_id"]: a for a in db.actions.find(mine)}
        assert all(goals[a["goal_id"]] == a["value_id"] for a in actions.values())
        logs = list(db.action_logs.find(mine))
        assert {log["status"] for log in logs} == {"done", "skipped"}
        assert all(log["occurrence_date"] >= actions[log["action_id"]]["start_date"].date().isoformat() for log in logs)
        assert db.profiles.count_documents({"_id": user["_id"]}) == 1
    assert "tester2@example.com: free" in capsys.readouterr().out


def test_rerun_keeps_users_and_reset_replaces_them(db):
    run(db, "-n", "1", "--weeks", "1")
    before = db.users.find_one()["_id"]
    run(db, "-n", "2", "--weeks", "0")
    assert db.users.count_documents({}) == 2 and db.users.find_one({"email": "tester1@example.com"})["_id"] == before
    run(db, "-n", "1", "--weeks", "1", "--reset")
    assert db.users.find_one({"email": "tester1@example.com"})["_id"] != before
    assert db["values"].count_documents({"user_id": before}) == 0


def test_delete_and_reset_leave_other_accounts_alone(db):
    db.users.insert_one({"_id": "real", "email": "tester1@example.com"})
    run(db, "-n", "2", "--reset", "--empty")
    assert db.users.count_documents({}) == 2 and db["values"].count_documents({}) == 0
    assert "onboarding" not in db.users.find_one({"email": "tester2@example.com"})
    run(db, "--delete")
    assert [u["_id"] for u in db.users.find()] == ["real"]


@pytest.mark.parametrize("uri", ["mongodb://db.example.com/", "mongodb+srv://localhost/", "mongodb://localhost,db.example.com/"])
def test_refuses_a_database_that_is_not_local(uri, capsys):
    assert seeder.main(["--mongo-uri", uri]) == 2
    assert "Refusing" in capsys.readouterr().err
