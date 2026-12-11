"""Abuse reports (I-06.18): one tap, auto-hide, auto-suspend after N independent reports."""
import datetime as dt

import pytest

from conftest import auth, insert_user
from social.candidates import candidate_ids
from social.models import MatchCandidate
from social.refs import make_ref
from social.reports import file_report
from social.rules import can_invite, can_see
from util.profiles import ensure_profile
from util.time_util import utcnow

NOW = dt.datetime(2026, 12, 4, 12)


def member(db, uid, verified=True):
    insert_user(db, user_id=uid, email=f"{uid}@x.io", date_of_birth=dt.datetime(1990, 1, 1),
                email_verified=verified, create_date=dt.datetime(2026, 1, 1))
    ensure_profile(db, db.users.find_one({"_id": uid}))
    db.profiles.update_one({"_id": uid}, {"$set": {
        "languages": ["en"], "country": "ES", "social.discoverable": True, "social.consent_matching_values.granted": True,
        "derived.top_values": ["family", "health"], "handle_lc": uid}})
    db["values"].insert_many([{"_id": f"{uid}v{i}", "user_id": uid, "title": f"V{i}"} for i in range(3)])


@pytest.fixture
def people(db):
    for uid in ("bad", "r1", "r2", "r3", "fresh", "u9"):
        member(db, uid)
    # Not independent: too new. Relative to the real clock, which the report endpoint reads (not the fixed NOW).
    db.users.update_one({"_id": "fresh"}, {"$set": {"create_date": utcnow()}})


def ref(app, viewer, target, kind="candidate"):
    with app.test_request_context("/"):
        return make_ref(viewer, target, kind=kind)


def report(client, app, reporter, target, **kw):
    body = {"target_ref": ref(app, reporter, target), "context": "card", "reason": "harassment", **kw}
    return client.post("/social/reports", headers=auth(reporter), json=body)


def test_one_tap_report_and_idempotent_repeat(client, app, db, people):
    res = report(client, app, "r1", "bad", note="rude")
    assert res.status_code == 201 and res.get_json()["status"] == "open"
    again = report(client, app, "r1", "bad")
    assert again.status_code == 200 and again.get_json()["id"] == res.get_json()["id"]
    stored = db.abuse_reports.find_one({})
    assert (stored["reporter"], stored["target_user"], stored["note"]) == ("r1", "bad", "rude")
    # the reported user's id isn't echoed back (the report's own id is random hex and may contain "bad")
    assert "bad" not in str({k: v for k, v in res.get_json().items() if k != "id"})


def test_bad_refs_look_like_unknown_people(client, app, db, people):
    for target_ref in (ref(app, "r2", "bad"), "forged", ref(app, "r1", "ghost")):
        res = client.post("/social/reports", headers=auth("r1"),
                          json={"target_ref": target_ref, "context": "card", "reason": "spam"})
        assert res.status_code == 404
    assert client.post("/social/reports", headers=auth("r1"),
                       json={"target_ref": ref(app, "r1", "bad", "user"), "context": "nope", "reason": "spam"}).status_code == 400
    assert client.post("/social/reports", json={}).status_code == 401


def test_reported_people_are_hidden_from_each_other(client, app, db, people):
    with app.app_context():
        assert can_see(db, "r1", "bad", NOW)
    report(client, app, "r1", "bad")
    with app.app_context():
        assert can_see(db, "r1", "bad", NOW).reason == "REPORTED"
        assert can_invite(db, "bad", "r1", NOW).reason == "REPORTED"             # no retaliation invite
        assert can_see(db, "r2", "bad", NOW)                                       # others unaffected (for now)


def test_suspended_users_vanish_from_matching(client, app, db, people):
    db.match_candidates.insert_many([
        MatchCandidate(user_id="u9", candidate_id="bad", score=.8, algo_version="v1").to_bson(),
        MatchCandidate(user_id="bad", candidate_id="u9", score=.8, algo_version="v1").to_bson()])
    report(client, app, "r1", "bad")
    report(client, app, "fresh", "bad")                                            # doesn't count
    report(client, app, "r2", "bad")
    assert db.users.find_one({"_id": "bad"}).get("social_suspended_until") is None
    report(client, app, "r3", "bad")                                               # third independent reporter
    user = db.users.find_one({"_id": "bad"})
    assert user["social_suspended_until"].year == 9999 and user["social_suspension"]["reason"] == "auto_reports"
    assert db.match_candidates.count_documents({}) == 0
    with app.app_context():
        assert can_see(db, "u9", "bad", NOW).reason == "NOT_ELIGIBLE"
        assert can_see(db, "bad", "u9", NOW).reason == "NOT_ELIGIBLE"
    status = client.get("/users/bad/social/eligibility", headers=auth("bad")).get_json()
    assert [r["code"] for r in status["reasons"]] == ["SOCIAL_SUSPENDED"] and status["reasons"][0]["params"] == {"until": None}


def test_threshold_is_configurable_and_window_bounded(db, people):
    old = NOW - dt.timedelta(days=31)
    file_report(db, "r1", "bad", "card", "spam", now=old)
    file_report(db, "r2", "bad", "card", "spam", now=NOW, config={"social_auto_suspend_reports": "2"})
    assert db.users.find_one({"_id": "bad"}).get("social_suspended_until") is None   # r1's report is too old
    _, _, suspended = file_report(db, "r3", "bad", "card", "spam", now=NOW, config={"social_auto_suspend_reports": 2})
    assert suspended
    assert candidate_ids(db, "u9")                                                    # still indexed; rules filter
