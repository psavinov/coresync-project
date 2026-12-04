"""Age gate: 16+ app, 18+ social (I-13.11)."""
import datetime as dt
from unittest import mock

import pytest
from freezegun import freeze_time

from controller import user_controller
from helpers import body
from test_email_verification import SIGNUP
from util.age import age_on, may_use_app, may_use_social
from util.profiles import ensure_profile


@pytest.fixture
def captcha_ok():
    with mock.patch.object(user_controller, "check_human", return_value=None):
        yield


@freeze_time("2024-05-10 12:00:00")
@pytest.mark.parametrize("dob, status, code", [
    ("2008-05-10", 200, None),                        # 16 today
    ("2008-05-11", 400, "AGE_RESTRICTED"),            # 16 tomorrow
    ("2008-05-09T00:00:00", 200, None),
    ("2030-01-01", 400, "AGE_RESTRICTED"),            # in the future
    (None, 400, "DOB_REQUIRED"),
    ("not a date", 400, "VALIDATION_ERROR"),
])
def test_signup_boundary_dates(client, db, captcha_ok, dob, status, code):
    payload = {**SIGNUP, "date_of_birth": dob}
    resp = client.post("/users", json=payload)
    assert resp.status_code == status, body(resp)
    if code:
        assert body(resp)["code"] == code
        assert db.users.count_documents({}) == 0
    if code == "AGE_RESTRICTED":
        assert "16 and over" in body(resp)["message"] and body(resp)["params"] == {"min_age": 16}


def test_age_helpers_and_leap_day_birthdays():
    assert age_on(dt.date(2008, 2, 29), dt.date(2024, 2, 28)) == 15
    assert age_on(dt.date(2008, 2, 29), dt.date(2024, 2, 29)) == 16
    assert age_on(dt.date(2008, 2, 29), dt.date(2025, 2, 28)) == 16
    assert not may_use_app(dt.date(2009, 3, 1), dt.date(2025, 2, 28))      # 16 tomorrow
    assert may_use_app(dt.datetime(2009, 2, 28), dt.date(2025, 2, 28))
    today = dt.date(2024, 5, 10)
    assert may_use_social({"date_of_birth": dt.datetime(2006, 5, 10)}, today)
    assert not may_use_social({"date_of_birth": dt.datetime(2006, 5, 11)}, today)
    assert not may_use_social({}, today) and not may_use_social(None, today)


@freeze_time("2024-05-10 12:00:00")
def test_social_features_are_18_plus(client, db, headers):
    db.users.update_one({"_id": "u1"}, {"$set": {"date_of_birth": dt.datetime(2007, 1, 1),            # 17
                                                  "email_verified": True}})
    db["values"].insert_many([{"_id": f"v{i}", "user_id": "u1", "title": f"V{i}"} for i in range(3)])  # I-06.04
    ensure_profile(db, db.users.find_one({"_id": "u1"}))
    db.profiles.update_one({"_id": "u1"}, {"$set": {"social.consent_matching_values.granted": True}})
    resp = client.patch("/users/u1/profile", headers=headers, json={"social": {"discoverable": True}})
    assert resp.status_code == 403 and body(resp)["code"] == "SOCIAL_AGE_RESTRICTED"
    assert client.patch("/users/u1/profile", headers=headers, json={"bio": "hi"}).status_code == 200
    db.users.update_one({"_id": "u1"}, {"$set": {"date_of_birth": dt.datetime(2006, 5, 10)}})         # 18 today
    ok = client.patch("/users/u1/profile", headers=headers, json={"social": {"discoverable": True}})
    assert ok.status_code == 200 and body(ok)["social"]["discoverable"] is True
