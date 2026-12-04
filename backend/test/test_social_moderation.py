"""Moderation endpoints (I-06.19): reports queue, sanctions, audit; moderation.access only."""
import datetime as dt

import pytest

from conftest import auth, insert_user, make_admin
from social.models import MatchCandidate
from social.reports import file_report
from social.rules import can_message

API = "/api/v1/admin/social/reports"


@pytest.fixture
def moderator(db):
    from rbac.assignments import grant
    insert_user(db, user_id="mod", email="mod@x.io", email_verified=True, mfa={"enabled": True})
    grant(db, "mod", "moderator", granted_by="t")
    return auth("mod", mfa=True)


@pytest.fixture
def reports(db):
    for uid in ("bad", "r1", "r2"):
        insert_user(db, user_id=uid, email=f"{uid}@x.io")
    now = dt.datetime.utcnow()
    a, _, _ = file_report(db, "r1", "bad", "card", "harassment", note="private words", now=now - dt.timedelta(hours=2))
    b, _, _ = file_report(db, "r2", "bad", "message", "spam", now=now - dt.timedelta(hours=1))
    return a["_id"], b["_id"]


def test_non_moderators_get_403(client, db, reports):
    insert_user(db, user_id="plain", email="plain@x.io", email_verified=True, mfa={"enabled": True})
    for headers in (auth("plain", mfa=True), auth("r1")):
        assert client.get(API, headers=headers).status_code == 403
        assert client.get(f"{API}/{reports[0]}", headers=headers).status_code == 403
        assert client.patch(f"{API}/{reports[0]}", headers=headers, json={"status": "dismissed"}).status_code == 403
        assert client.post("/api/v1/admin/users/bad/suspend", headers=headers,
                           json={"action": "ban", "reason": "x"}).status_code == 403
    assert client.get(API).status_code == 401
    assert db.users.find_one({"_id": "bad"}).get("social_suspended_until") is None


def test_queue_detail_and_update_are_audited(client, db, reports, moderator):
    items = client.get(f"{API}?status=open", headers=moderator).get_json()["items"]
    assert [i["id"] for i in items] == [reports[1], reports[0]]
    page = client.get(f"{API}?limit=1", headers=moderator).get_json()
    assert len(page["items"]) == 1 and page["next_before"]
    assert client.get(f"{API}?status=nope", headers=moderator).status_code == 400
    client.get(f"{API}?target_user=bad", headers=moderator)
    detail = client.get(f"{API}/{reports[0]}", headers=moderator).get_json()
    assert detail["report"]["note"] == "private words" and [r["id"] for r in detail["other_reports"]] == [reports[1]]
    assert detail["target_standing"] == {"suspended": False, "until": None, "banned": False, "suspension": None,
                                         "warnings": 0}
    res = client.patch(f"{API}/{reports[0]}", headers=moderator, json={"status": "dismissed"})
    assert res.status_code == 200 and res.get_json()["handled_by"] == "mod"
    assert client.patch(f"{API}/{reports[0]}", headers=moderator, json={"status": "open"}).status_code == 400
    assert client.get(f"{API}/missing", headers=moderator).status_code == 404
    actions = [e["action"] for e in db.audit_log.find({"actor": "user:mod"}).sort("at", 1)]
    for action in ("report.lookup", "report.view", "report.update"):
        assert action in actions
    assert "private words" not in str(list(db.audit_log.find({})))


def test_sanctions(client, db, reports, moderator):
    db.match_candidates.insert_one(MatchCandidate(user_id="r1", candidate_id="bad", score=.5, algo_version="v").to_bson())
    url = "/api/v1/admin/users/bad/suspend"
    assert client.post(url, headers=moderator, json={"action": "suspend", "reason": "x"}).status_code == 400
    res = client.post(url, headers=moderator, json={"action": "suspend", "days": 7, "reason": "harassment",
                                                     "report_id": reports[0]})
    standing = res.get_json()
    assert res.status_code == 200 and standing["suspended"] and not standing["banned"] and standing["until"]
    assert db.match_candidates.count_documents({}) == 0
    assert db.abuse_reports.find_one({"_id": reports[0]})["status"] == "actioned"
    db.contacts.insert_one({"_id": "c", "users": ["bad", "r2"], "pair_key": "bad:r2", "active": True})
    assert can_message(db, "bad", "r2").reason == "SOCIAL_SUSPENDED"
    notices = [n["i18n"]["code"] for n in db.notifications.find({"user_id": "bad"})]
    assert "SOCIAL_SUSPENDED" in notices

    assert client.post(url, headers=moderator, json={"action": "ban", "reason": "again"}).get_json()["banned"]
    lifted = client.post(url, headers=moderator, json={"action": "lift", "reason": "appeal accepted"}).get_json()
    assert not lifted["suspended"] and db.users.find_one({"_id": "bad"}).get("social_suspended_until") is None
    warned = client.post(url, headers=moderator, json={"action": "warn", "reason": "tone"}).get_json()
    assert warned["warnings"] == 1
    assert {"SOCIAL_BANNED", "SOCIAL_RESTORED", "SOCIAL_WARNING"} <= {
        n["i18n"]["code"] for n in db.notifications.find({"user_id": "bad"})}
    actions = {e["action"] for e in db.audit_log.find({"target_id": "bad"})}
    assert {"social.suspend", "social.ban", "social.lift", "social.warn"} <= actions
    assert client.post("/api/v1/admin/users/ghost/suspend", headers=moderator,
                       json={"action": "warn", "reason": "x"}).status_code == 404
    assert client.post("/api/v1/admin/users/mod/suspend", headers=moderator,
                       json={"action": "ban", "reason": "x"}).status_code == 400


def test_admins_may_moderate_too(client, db, reports):
    headers = make_admin(db)
    assert client.get(API, headers=headers).status_code == 200


def test_until_is_reported(client, db, reports, moderator):
    client.post("/api/v1/admin/users/bad/suspend", headers=moderator, json={"action": "suspend", "days": 3, "reason": "x"})
    until = db.users.find_one({"_id": "bad"})["social_suspended_until"]
    assert dt.timedelta(days=2.9) < until - dt.datetime.utcnow() < dt.timedelta(days=3.1)
