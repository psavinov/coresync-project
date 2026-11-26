"""users → profiles back-fill (I-05.03)."""
import datetime as dt
import importlib
import random

import mongomock

from db.indexes import PROFILE_INDEXES, create_indexes
from util.profiles import country_from_location, ensure_profile

m = importlib.import_module("migrations.versions.0018_users_to_profiles")


def fresh_db():
    db = mongomock.MongoClient().get_database("profiles_migration")
    create_indexes(db, PROFILE_INDEXES)
    return db


USERS = [
    {"_id": "u1", "name": "Ada Lovelace", "location": "London, United Kingdom", "date_of_birth": dt.datetime(1990, 6, 1),
     "agreed_with_terms": True, "subscribed_to_news": True, "create_date": dt.datetime(2023, 4, 2)},
    {"_id": "u2", "name": "José Núñez", "location": "somewhere near the sea", "agreed_with_terms": True},
    {"_id": "u3", "name": "", "location": "Madrid, ES", "date_of_birth": dt.datetime(2015, 1, 1)},
    {"_id": "u4", "name": "Admin"},
]


def test_backfill_creates_private_profiles_with_provisional_handles():
    db = fresh_db()
    db.users.insert_many([dict(u) for u in USERS])
    m.up(db, random.Random(1))
    profiles = {p["_id"]: p for p in db.profiles.find()}
    assert set(profiles) == {"u1", "u2", "u3", "u4"}
    ada = profiles["u1"]
    assert ada["display_name"] == "Ada Lovelace" and ada["handle"].startswith("ada-lovelace-")
    assert ada["country"] == "GB" and ada["city_id"] is None and ada["derived"]["age_bracket"] == "35-44"
    assert ada["created_at"] == dt.datetime(2023, 4, 2)
    assert ada["social"]["discoverable"] is False and ada["social"]["consent_matching_values"]["granted"] is False
    assert ada["social"]["show"]["city"] is False and ada["social"]["show"]["age_bracket"] is False
    assert profiles["u2"]["handle"].startswith("jose-nunez-") and profiles["u2"]["country"] is None
    assert profiles["u3"]["display_name"] == "Member" and profiles["u3"]["country"] == "ES"
    assert profiles["u3"]["derived"]["age_bracket"] == "under_18"
    assert profiles["u4"]["handle"].startswith("member-")               # "admin" is reserved
    assert len({p["handle_lc"] for p in profiles.values()}) == 4


def test_consents_are_recorded_once_with_source_migration():
    db = fresh_db()
    db.users.insert_many([dict(u) for u in USERS])
    m.up(db, random.Random(1))
    ada = {c["kind"]: c for c in db.consents.find({"user_id": "u1"})}
    assert set(ada) == {"terms", "privacy", "marketing"}
    assert ada["terms"]["version"] == "legacy" and ada["marketing"]["granted"] is True
    assert all(c["source"] == "migration" for c in ada.values())
    assert {c["kind"] for c in db.consents.find({"user_id": "u3"})} == {"marketing"}


def test_rerunning_changes_nothing():
    db = fresh_db()
    db.users.insert_many([dict(u) for u in USERS])
    m.up(db, random.Random(1))
    before = (list(db.profiles.find().sort("_id")), list(db.consents.find().sort("_id")))
    m.up(db, random.Random(2))
    assert (list(db.profiles.find().sort("_id")), list(db.consents.find().sort("_id"))) == before
    m.down(db)
    assert db.consents.count_documents({}) == 0 and db.profiles.count_documents({}) == 4


def test_handle_collisions_are_retried_and_batches_cover_everyone(monkeypatch):
    db = fresh_db()
    monkeypatch.setattr(m, "BATCH", 2)
    db.users.insert_many([{"_id": f"x{i}", "name": "Sam"} for i in range(5)])

    class Clash(random.Random):
        """Returns 1000 twice before moving on, so the second user collides once."""
        calls = 0

        def randint(self, a, b):
            Clash.calls += 1
            return 1000 if Clash.calls <= 2 else 1000 + Clash.calls

    m.up(db, Clash())
    assert db.profiles.count_documents({}) == 5
    assert len({p["handle_lc"] for p in db.profiles.find()}) == 5


def test_signup_creates_a_profile(client, db, outbox):
    from unittest import mock

    from controller import user_controller
    from test_email_verification import SIGNUP
    with mock.patch.object(user_controller, "check_human", return_value=None):
        resp = client.post("/users", json=SIGNUP)
    assert resp.status_code in (200, 201)
    uid = resp.get_json()["_id"]
    assert db.profiles.find_one({"_id": uid})["social"]["discoverable"] is False
    profile, created = ensure_profile(db, db.users.find_one({"_id": uid}))
    assert not created and profile["_id"] == uid


def test_country_parsing_is_conservative():
    assert country_from_location("Barcelona, España") == "ES"
    assert country_from_location("Москва, Россия") == "RU"
    assert country_from_location("Paris") is None and country_from_location("Paris, Texas") is None
    assert country_from_location(None) is None and country_from_location("  ") is None
