"""B-008: the age range follows from the date of birth (sign-up, update, read, back-fill)."""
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
def test_signup_stores_the_age_range(client, db):
    resp = client.post("/users", json={**SIGNUP, "age_range": "18-24"})   # a contradicting choice is overridden
    assert resp.status_code in (200, 201)
    expected = age_range_for(datetime.date(1990, 1, 1), datetime.date.today())
    assert db.users.find_one({"email": "new@example.com"})["age_range"] == expected


def test_changing_the_dob_updates_the_age_range(client, db, headers):
    dob = datetime.date.today().replace(year=datetime.date.today().year - 30) - datetime.timedelta(days=1)
    resp = client.patch("/users/u1", headers=headers, json={"date_of_birth": dob.isoformat() + "T00:00:00"})
    assert resp.status_code == 200
    assert body(resp)["age_range"] == "25-34"
    assert db.users.find_one({"_id": "u1"})["age_range"] == "25-34"


def test_age_range_is_derived_on_read_when_a_dob_is_on_file(client, db, headers):
    db.users.update_one({"_id": "u1"}, {"$set": {"date_of_birth": datetime.datetime(1950, 1, 1), "age_range": "18-24"}})
    resp = client.patch("/users/u1", headers=headers, json={"location": "Madrid"})
    assert body(resp)["age_range"] == "65+"


def test_without_a_dob_the_age_range_stays_a_free_choice(client, db, headers):
    db.users.update_one({"_id": "u1"}, {"$set": {"date_of_birth": None}})
    resp = client.patch("/users/u1", headers=headers, json={"age_range": "45-54"})
    assert body(resp)["age_range"] == "45-54"


def test_migration_backfills_age_range(db):
    db.users.insert_many([
        {"_id": "a", "email": "a@x.io", "date_of_birth": datetime.datetime(1950, 1, 1), "age_range": None},
        {"_id": "b", "email": "b@x.io", "date_of_birth": datetime.datetime(1950, 1, 1), "age_range": "18-24"},
        {"_id": "c", "email": "c@x.io", "date_of_birth": None, "age_range": "35-44"},
    ])
    importlib.import_module("migrations.versions.0027_age_range_from_dob").up(db)
    assert [db.users.find_one({"_id": i})["age_range"] for i in "abc"] == ["65+", "65+", "35-44"]
