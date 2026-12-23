"""Consent records and API (plans/11 I-05.14)."""
import datetime

import pytest

from auth import consents
from db.model.profile import Profile
from helpers import body

URL = "/users/u1/consents"


def post(client, headers, user_id="u1", **data):
    return client.post(f"/users/{user_id}/consents", json=data, headers=headers)


@pytest.fixture
def profile(db, user):
    doc = Profile.model_validate({"_id": user["_id"], "display_name": "Test", "handle": "test-1234",
                                  "social": {"discoverable": True,
                                             "consent_matching_values": {"granted": True, "version": "2026-11"}}})
    db.profiles.insert_one(doc.to_bson())
    return doc


def test_empty_state_lists_every_kind(client, headers):
    data = body(client.get(URL, headers=headers))
    assert data["current"] == {k: None for k in consents.KINDS}
    assert data["history"] == [] and data["versions"]["terms"] == consents.DEFAULT_VERSIONS["terms"]


def test_full_audit_trail_per_kind(client, db, headers):
    for granted in (True, False, True):
        assert post(client, headers, kind="marketing", granted=granted).status_code == 201
    assert post(client, headers, kind="terms", granted=True, source="reconsent").status_code == 201

    records = list(db.consents.find({"user_id": "u1", "kind": "marketing"}))
    assert [r["granted"] for r in records] == [True, False, True]          # append-only, nothing overwritten
    for r in records:
        assert set(r) == {"_id", "user_id", "kind", "version", "granted", "at", "ip_hash", "source"}
        assert r["version"] == "2026-11" and r["ip_hash"] and r["ip_hash"] != "127.0.0.1"

    data = body(client.get(URL, headers=headers))
    assert data["current"]["marketing"]["granted"] is True
    assert data["current"]["terms"]["source"] == "reconsent"
    assert data["current"]["analytics"] is None
    assert len(data["history"]) == 4 and data["history"][0]["kind"] == "terms"   # newest first


def test_marketing_mirrors_subscribed_to_news(client, db, headers):
    post(client, headers, kind="marketing", granted=True)
    assert db.users.find_one({"_id": "u1"})["subscribed_to_news"] is True
    post(client, headers, kind="marketing", granted=False)
    assert db.users.find_one({"_id": "u1"})["subscribed_to_news"] is False


def test_withdrawing_matching_consent_hides_and_purges(client, db, headers, profile):
    db.match_candidates.insert_many([{"user_id": "u1", "candidate_id": "u9"},
                                     {"user_id": "u9", "candidate_id": "u1"},
                                     {"user_id": "u8", "candidate_id": "u9"}])
    assert post(client, headers, kind="matching_values", granted=False).status_code == 201
    social = db.profiles.find_one({"_id": "u1"})["social"]
    assert social["discoverable"] is False
    assert social["consent_matching_values"]["granted"] is False
    assert db.match_candidates.count_documents({}) == 1

    post(client, headers, kind="matching_values", granted=True)
    social = db.profiles.find_one({"_id": "u1"})["social"]
    assert social["consent_matching_values"]["granted"] is True
    assert social["discoverable"] is False      # granting consent never makes anyone discoverable


def test_withdrawing_analytics_consent_unlinks_past_events(app, client, db, headers):
    """SF-037: events recorded under consent lose their pseudonymous actor on withdrawal (kept as anonymous counts);
    other users' and anonymous visitors' events are untouched, and the export no longer finds them."""
    from analytics.tracking import actor_for
    from util.data_export import collect
    salts = [{"_id": "p1", "secret": "s1"}, {"_id": "p2", "secret": "s2"}]
    db.analytics_salts.insert_many(salts)
    mine = [actor_for("u1", s["secret"]) for s in salts]
    db.events.insert_many([{"_id": "e1", "name": "goal_created", "actor": mine[0]},
                           {"_id": "e2", "name": "goal_created", "actor": mine[1]},
                           {"_id": "e3", "name": "goal_created", "actor": actor_for("u2", "s1")},
                           {"_id": "e4", "name": "page_viewed", "actor": "a:visitor"}])
    assert post(client, headers, kind="analytics", granted=False).status_code == 201
    assert [db.events.find_one({"_id": i})["actor"] for i in ("e1", "e2")] == [None, None]
    assert db.events.count_documents({}) == 4                                  # kept, only unlinked
    assert db.events.find_one({"_id": "e3"})["actor"] == actor_for("u2", "s1")
    assert db.events.find_one({"_id": "e4"})["actor"] == "a:visitor"
    with app.app_context():
        assert collect(db, "u1")["analytics_events"] == []


def test_withdraw_hook_failure_does_not_lose_the_record(client, db, headers, monkeypatch):
    def broken(db, user_id):
        raise RuntimeError("boom")
    monkeypatch.setitem(consents.ON_WITHDRAW, "analytics", [broken])
    assert post(client, headers, kind="analytics", granted=False).status_code == 201
    assert db.consents.count_documents({"kind": "analytics"}) == 1


def test_validation(client, headers):
    assert post(client, headers, kind="cookies", granted=True).status_code == 400
    assert post(client, headers, kind="marketing").status_code == 400
    assert post(client, headers, kind="terms", granted=False).status_code == 400
    assert post(client, headers, kind="privacy", granted=False).status_code == 400


def test_client_cannot_choose_the_version_or_source(client, db, headers):
    post(client, headers, kind="marketing", granted=True, version="1999-01", source="hacker")
    doc = db.consents.find_one({"kind": "marketing"})
    assert doc["version"] == "2026-11" and doc["source"] == "settings"


def test_versions_come_from_config(client, db, app, headers):
    app.config["consent_versions"] = '{"terms": "2027-01", "bogus": "x"}'
    try:
        post(client, headers, kind="terms", granted=True)
        versions = body(client.get(URL, headers=headers))["versions"]
    finally:
        app.config.pop("consent_versions")
    assert db.consents.find_one({"kind": "terms"})["version"] == "2027-01"
    assert versions["terms"] == "2027-01" and "bogus" not in versions and versions["privacy"] == consents.DEFAULT_VERSIONS["privacy"]
    app.config["consent_versions"] = "not json"
    try:
        assert consents.consent_versions(app.config) == consents.DEFAULT_VERSIONS
    finally:
        app.config.pop("consent_versions")


def test_only_the_owner(client, headers, other_user):
    from conftest import auth
    assert client.get(URL).status_code == 401
    assert client.get(URL, headers=auth("u2")).status_code == 403
    assert client.post(URL, json={"kind": "marketing", "granted": True}, headers=auth("u2")).status_code == 403


def test_record_consent_outside_a_request(app, db, user):
    with app.app_context():
        doc = consents.record_consent("u1", "terms", True, source="migration",
                                      at=datetime.datetime(2026, 1, 1))
    assert doc["ip_hash"] is None and doc["source"] == "migration"
    with app.app_context(), pytest.raises(ValueError):
        consents.record_consent("u1", "nope", True)


# --- re-consent (I-13.10) ----------------------------------------------------------------

from unittest import mock  # noqa: E402

from controller import user_controller  # noqa: E402
from test_auth import basic  # noqa: E402

SIGNUP = {"date_of_birth": "1990-06-01T00:00:00", "name": "Ada", "email": "ada@example.com", "password": "s3cure-Pa55word", "agreed_with_terms": True,
          "subscribed_to_news": True, "altcha": "p"}


def login(client, email="user@example.com", password="secret123"):
    return body(client.post("/auth/login", headers=basic(email, password)))


def test_signup_records_terms_privacy_and_marketing(client, db):
    with mock.patch.object(user_controller, "check_human", return_value=None):
        data = body(client.post("/users", json=SIGNUP))
    assert data["consent_required"] == []
    records = {d["kind"]: d for d in db.consents.find({"user_id": data["_id"]})}
    assert set(records) == {"terms", "privacy", "marketing"}
    assert all(r["source"] == "signup" and r["granted"] for r in records.values())
    user = db.users.find_one({"_id": data["_id"]})
    assert user["accepted_versions"] == {"terms": "2026-12", "privacy": "2026-12-23"}   # SF-039/SF-041: published
    assert "accepted_versions" not in data           # internal; the client only sees consent_required


def test_users_without_versioned_consent_are_asked_once(client, user):
    data = login(client)
    assert data["consent_required"] == ["terms", "privacy"]
    headers = {"Authorization": f"Bearer {data['token']}"}
    for kind in data["consent_required"]:
        assert post(client, headers, kind=kind, granted=True, source="reconsent").status_code == 201
    assert login(client)["consent_required"] == []
    assert body(client.post("/auth/refresh", headers={"X-CoreSync-Client": "web"}))["consent_required"] == []


def test_users_who_accepted_the_unpublished_2026_11_texts_are_asked_once(client, db):
    """SF-039: terms/privacy 2026-11 were recorded before any document was published; the published 2026-12 versions
    must be accepted once."""
    from conftest import insert_user
    insert_user(db, "old", "old@example.com", accepted_versions={"terms": "2026-11", "privacy": "2026-11"})
    assert login(client, "old@example.com")["consent_required"] == ["terms", "privacy"]


def test_the_privacy_policy_naming_stripe_is_accepted_again(client, db):
    """SF-041: the policy now names Stripe; accounts that accepted the 2026-12 version are asked once more."""
    from conftest import insert_user
    insert_user(db, "old", "old@example.com", accepted_versions={"terms": "2026-12", "privacy": "2026-12"})
    assert login(client, "old@example.com")["consent_required"] == ["privacy"]


def test_bumping_a_version_prompts_every_user_once(client, db, app):
    from conftest import insert_user
    current = {"terms": "2026-12", "privacy": "2026-12-23"}
    insert_user(db, "a", "a@example.com", accepted_versions=dict(current))
    insert_user(db, "b", "b@example.com", accepted_versions=dict(current))
    assert login(client, "a@example.com")["consent_required"] == []

    app.config["consent_versions"] = {"terms": "2027-01"}
    try:
        for email in ("a@example.com", "b@example.com"):
            data = login(client, email)
            assert data["consent_required"] == ["terms"]
            r = post(client, {"Authorization": f"Bearer {data['token']}"}, data["_id"], kind="terms", granted=True,
                     source="reconsent")
            assert r.status_code == 201, r.get_data(as_text=True)
            assert login(client, email)["consent_required"] == []       # once
        assert db.consents.count_documents({"kind": "terms", "version": "2027-01", "source": "reconsent"}) == 2
    finally:
        app.config.pop("consent_versions")


def test_profile_update_records_marketing_changes(client, db, user, headers):
    resp = client.patch("/users/u1", json={"subscribed_to_news": True}, headers=headers)
    assert body(resp)["consent_required"] == ["terms", "privacy"]
    client.patch("/users/u1", json={"subscribed_to_news": True}, headers=headers)     # unchanged: no record
    client.patch("/users/u1", json={"name": "New"}, headers=headers)
    assert [d["granted"] for d in db.consents.find({"kind": "marketing"})] == [True]
