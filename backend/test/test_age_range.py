"""B-008 age range helper and back-fill; I-05.21: gender and age range are no longer collected."""
import datetime
import importlib

import pytest

from helpers import body
from test_users import SIGNUP, captcha_ok  # noqa: F401 (fixture)
from util.age import age_range_for

TODAY = datetime.date(2026, 11, 27)


@pytest.mark.parametrize("dob, expected", [
    ("2010-11-28", "0-17"), ("2008-11-27", "18-24"), ("2008-11-28", "0-17"), ("2002-11-27", "18-24"),
    ("2001-11-27", "25-34"), ("1990-01-01", "35-44"), ("1980-06-01", "45-54"), ("1970-06-01", "55-64"),
    ("1961-11-28", "55-64"), ("1961-11-27", "65+"), ("1930-01-01", "65+"),
])
def test_age_range_for(dob, expected):
    assert age_range_for(datetime.date.fromisoformat(dob), TODAY) == expected
    assert age_range_for(datetime.datetime.fromisoformat(dob), TODAY) == expected


def test_age_range_for_without_dob():
    assert age_range_for(None, TODAY) is None


@pytest.mark.usefixtures("captcha_ok")
def test_signup_no_longer_stores_gender_or_age_range(client, db):
    resp = client.post("/users", json={**SIGNUP, "age_range": "18-24", "gender": "female"})   # I-05.21: ignored
    assert resp.status_code in (200, 201)
    stored = db.users.find_one({"email": "new@example.com"})
    assert "age_range" not in stored and "gender" not in stored
    assert "age_range" not in body(resp) and "gender" not in body(resp)


def test_updates_ignore_retired_fields_and_responses_hide_old_values(client, db, headers):
    db.users.update_one({"_id": "u1"}, {"$set": {"gender": "male", "age_range": "25-34"}})
    resp = client.patch("/users/u1", headers=headers,
                        json={"date_of_birth": "1995-06-01T00:00:00", "gender": "robot", "age_range": "99+"})
    assert resp.status_code == 200
    assert "age_range" not in body(resp) and "gender" not in body(resp)
    stored = db.users.find_one({"_id": "u1"})
    assert stored["gender"] == "male" and stored["age_range"] == "25-34"          # untouched until the purge


def test_purge_retired_fields(db, capsys):
    from util.retired_fields import main, purge
    db.users.insert_many([{"_id": "a", "email": "a@x.io", "gender": "male"},
                          {"_id": "b", "email": "b@x.io", "age_range": "18-24", "location": "x"},
                          {"_id": "c", "email": "c@x.io"}])
    assert purge(db) == {"users": 2, "purged": 0}
    assert db.users.find_one({"_id": "a"})["gender"] == "male"                   # dry run by default
    assert purge(db, confirm=True) == {"users": 2, "purged": 2}
    assert db.users.find_one({"_id": "b"}) == {"_id": "b", "email": "b@x.io", "location": "x"}
    assert purge(db, ("location",), confirm=True)["purged"] == 1
    assert main([]) == 0 and "dry run" in capsys.readouterr().out


def test_migration_backfills_age_range(db):
    db.users.insert_many([
        {"_id": "a", "email": "a@x.io", "date_of_birth": datetime.datetime(1950, 1, 1), "age_range": None},
        {"_id": "b", "email": "b@x.io", "date_of_birth": datetime.datetime(1950, 1, 1), "age_range": "18-24"},
        {"_id": "c", "email": "c@x.io", "date_of_birth": None, "age_range": "35-44"},
    ])
    importlib.import_module("migrations.versions.0027_age_range_from_dob").up(db)
    assert [db.users.find_one({"_id": i})["age_range"] for i in "abc"] == ["65+", "65+", "35-44"]
