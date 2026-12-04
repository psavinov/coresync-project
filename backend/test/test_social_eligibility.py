"""Social eligibility checks (I-06.04): 18+, verified email, account ≥ 7 days, ≥ 3 values, matching consent."""
import datetime as dt

import pytest
from freezegun import freeze_time

from conftest import auth, insert_user
from social.eligibility import CODES, check, is_social_eligible, social_eligibility
from util.profiles import ensure_profile

NOW = dt.datetime(2026, 12, 4, 12)
ADULT = {"date_of_birth": dt.datetime(1990, 1, 1), "email_verified": True, "create_date": dt.datetime(2026, 11, 1)}
CONSENTED = {"social": {"consent_matching_values": {"granted": True}}}


def test_eligible():
    assert check(ADULT, CONSENTED, 3, NOW).to_json() == {"eligible": True, "reasons": []}


@pytest.mark.parametrize("user, profile, values, code, params", [
    ({**ADULT, "date_of_birth": None}, CONSENTED, 3, "SOCIAL_AGE_RESTRICTED", {"min_age": 18}),
    ({**ADULT, "date_of_birth": dt.datetime(2008, 12, 5)}, CONSENTED, 3, "SOCIAL_AGE_RESTRICTED", {"min_age": 18}),
    ({**ADULT, "email_verified": False}, CONSENTED, 3, "EMAIL_NOT_VERIFIED", {}),
    ({**ADULT, "create_date": dt.datetime(2026, 11, 30)}, CONSENTED, 3, "ACCOUNT_TOO_NEW",
     {"days": 7, "available_at": "2026-12-07T00:00:00"}),
    (ADULT, CONSENTED, 2, "TOO_FEW_VALUES", {"have": 2, "need": 3}),
    (ADULT, {"social": {}}, 3, "MATCHING_CONSENT_MISSING", {}),
    ({**ADULT, "social_suspended_until": dt.datetime(2026, 12, 10)}, CONSENTED, 3, "SOCIAL_SUSPENDED",
     {"until": "2026-12-10T00:00:00"}),
    ({**ADULT, "social_suspended_until": dt.datetime.max}, CONSENTED, 3, "SOCIAL_SUSPENDED", {"until": None}),
])
def test_each_failing_reason_has_its_own_code(user, profile, values, code, params):
    verdict = check(user, profile, values, NOW)
    assert not verdict.eligible and verdict.codes == [code]
    assert verdict.reasons[0]["params"] == params and verdict.reasons[0]["message"]


def test_everything_missing_lists_every_reason_in_order():
    assert check(None, None, 0, NOW).codes == list(CODES[:5])
    assert check({**ADULT, "social_suspended_until": dt.datetime(2026, 1, 1)}, CONSENTED, 3, NOW).eligible  # over


@pytest.fixture
def ann(db):
    insert_user(db, user_id="u1", email="ann@example.com", **ADULT)
    ensure_profile(db, db.users.find_one({"_id": "u1"}))
    db.profiles.update_one({"_id": "u1"}, {"$set": {"social.consent_matching_values.granted": True}})
    return auth


def add_values(db, n, archived=0):
    db["values"].insert_many([{"_id": f"v{i}", "user_id": "u1", "title": f"V{i}",
                               "archived_at": NOW if i < archived else None} for i in range(n)])


def test_db_lookup_counts_active_values_only(db, ann):
    add_values(db, 4, archived=2)
    assert social_eligibility(db, "u1", NOW).codes == ["TOO_FEW_VALUES"]
    db["values"].update_one({"_id": "v0"}, {"$set": {"archived_at": None}})
    assert is_social_eligible(db, "u1", NOW)


def test_opt_in_is_refused_with_the_specific_code(client, db, ann):
    add_values(db, 2)
    with freeze_time(NOW):
        headers = auth("u1")
        res = client.patch("/users/u1/profile", headers=headers, json={"social": {"discoverable": True}})
        assert res.status_code == 403 and res.get_json()["code"] == "TOO_FEW_VALUES"
        assert [r["code"] for r in res.get_json()["reasons"]] == ["TOO_FEW_VALUES"]
        status = client.get("/users/u1/social/eligibility", headers=headers).get_json()
        assert status["eligible"] is False and status["reasons"][0]["params"] == {"have": 2, "need": 3}
        add_values_extra = {"_id": "v9", "user_id": "u1", "title": "V9", "archived_at": None}
        db["values"].insert_one(add_values_extra)
        res = client.patch("/users/u1/profile", headers=headers, json={"social": {"discoverable": True}})
        assert res.status_code == 200 and res.get_json()["social"]["discoverable"] is True
        assert client.get("/users/u1/social/eligibility", headers=headers).get_json() == {"eligible": True,
                                                                                         "reasons": []}


def test_already_discoverable_profiles_can_still_be_edited(client, db, ann):
    add_values(db, 3)
    with freeze_time(NOW):
        headers = auth("u1")
        assert client.patch("/users/u1/profile", headers=headers, json={"social": {"discoverable": True}}).status_code == 200
        db["values"].delete_many({})                                    # falls below 3 later
        assert client.patch("/users/u1/profile", headers=headers, json={"bio": "hi"}).status_code == 200


def test_eligibility_is_private(client, db, ann):
    insert_user(db, user_id="u2", email="bob@example.com")
    assert client.get("/users/u1/social/eligibility", headers=auth("u2")).status_code in (403, 404)
