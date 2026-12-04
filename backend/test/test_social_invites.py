"""Send an invite (I-06.11): presets, filters, one pending per pair, weekly limit, no leaks."""
import datetime as dt
import json
from pathlib import Path

import pytest

from conftest import auth, default_role, insert_user
from social import pair_key
from social.content_filter import fingerprint
from social.invites import PRESETS
from social.matching import recompute_for
from social.models import Block, Cooldown
from social.refs import make_ref
from util.profiles import ensure_profile

VALUES = ["family", "health", "growth"]
LOCALES = Path(__file__).resolve().parents[2] / "frontend" / "coresync" / "src" / "locales"


def member(db, uid, **social):
    insert_user(db, user_id=uid, email=f"{uid}@x.io", name=f"Name {uid}", date_of_birth=dt.datetime(1990, 1, 1),
                email_verified=True, create_date=dt.datetime(2026, 1, 1), last_active_at=dt.datetime.utcnow())
    ensure_profile(db, db.users.find_one({"_id": uid}))
    db.profiles.update_one({"_id": uid}, {"$set": {
        "handle": f"handle_{uid}", "handle_lc": f"handle_{uid}", "languages": ["en"], "country": "ES",
        "social.discoverable": True, "social.consent_matching_values.granted": True, "derived.top_values": VALUES,
        **{f"social.{k}": v for k, v in social.items()}}})
    db["values"].insert_many([{"_id": f"{uid}-{k}", "user_id": uid, "title": k, "template_key": k, "weight": 3,
                               "archived_at": None} for k in VALUES])


@pytest.fixture
def people(app, db):
    for uid in ("me", "them", "p1", "p2"):
        member(db, uid)
    with app.app_context():
        recompute_for(db, "me")
    return db


def ref(app, viewer, target):
    with app.test_request_context("/"):
        return make_ref(viewer, target, kind="candidate")


def send(client, app, target, viewer="me", **body):
    body.setdefault("preset_id", "accountability")
    return client.post("/social/invites", headers=auth(viewer), json={"candidate_ref": ref(app, viewer, target), **body})


def test_send_with_preset_stores_invite_purges_and_notifies(client, app, people):
    db = people
    alias_seen = db.match_candidates.find_one({"user_id": "me", "candidate_id": "them"})["alias"]
    res = send(client, app, "them")
    assert res.status_code == 201
    out = res.get_json()
    assert set(out) == {"id", "status", "expires_at"} and out["status"] == "pending" and "them" not in json.dumps(out)
    invite = db.invites.find_one({"_id": out["id"]})
    assert invite["from_user"] == "me" and invite["to_user"] == "them" and invite["preset_id"] == "accountability"
    assert invite["alias_to"] == alias_seen and invite["alias_from"]
    assert (invite["expires_at"] - invite["created_at"]).days == 14
    assert db.match_candidates.count_documents({"user_id": "me", "candidate_id": "them"}) == 0
    assert db.match_candidates.count_documents({"user_id": "them", "candidate_id": "me"}) == 0
    note = db.notifications.find_one({"user_id": "them"})
    assert note["type"] == "invite.received" and note["i18n"]["code"] == "INVITE_RECEIVED"
    assert "me" not in json.dumps(note["i18n"]) and note["data"] == {"invite_id": out["id"]}


def test_one_pending_invite_per_pair_either_way(client, app, people):
    assert send(client, app, "them").status_code == 201
    again = send(client, app, "them")
    assert again.status_code == 409 and again.get_json()["code"] == "INVITE_PENDING"
    back = send(client, app, "me", viewer="them")
    assert back.status_code == 409


def test_custom_message_and_validation(client, app, people):
    db = people
    res = send(client, app, "them", preset_id=None, message="  Want to keep each other going on health goals?  ")
    assert res.status_code == 201
    assert db.invites.find_one({"_id": res.get_json()["id"]})["message"] == "Want to keep each other going on health goals?"
    assert db.content_fingerprints.count_documents({"user_id": "me"}) == 1
    for body in ({"preset_id": None}, {"preset_id": "nope"}, {"preset_id": None, "message": "   "},
                 {"message": "x" * 201}, {"extra": 1}):
        assert send(client, app, "p1", **body).status_code == 400, body


@pytest.mark.parametrize("message, finding", [
    ("Write me at someone@example.com", "EMAIL"),
    ("See https://example.com", "LINK"),
    ("call +34 600 123 456", "PHONE"),
    ("you are a fucking idiot", "PROFANITY"),
])
def test_filtered_messages_are_blocked_and_cost_nothing(client, app, people, message, finding):
    res = send(client, app, "them", preset_id=None, message=message)
    assert res.status_code == 422
    body = res.get_json()
    assert body["code"] == "CONTENT_BLOCKED" and finding in body["findings"]
    assert people.invites.count_documents({}) == 0
    assert send(client, app, "them").status_code == 201               # the weekly quota wasn't spent


def test_spam_same_text_to_many_people(client, app, people):
    db = people
    text = "Hello there, shall we team up on goals?"
    for i in range(4):
        db.content_fingerprints.insert_one({"user_id": "me", "hash": fingerprint(text), "recipient": f"x{i}",
                                            "at": dt.datetime.utcnow()})
    res = send(client, app, "them", preset_id=None, message=text)
    assert res.status_code == 422 and res.get_json()["findings"] == ["SPAM"]


def test_weekly_limit_by_role(client, app, people):
    assert send(client, app, "them").status_code == 201
    res = send(client, app, "p1")                                         # free: 1 a week
    assert res.status_code == 403
    body = res.get_json()
    assert body["code"] == "LIMIT_REACHED" and body["feature"] == "social.invites_per_week" and body["resets_at"]
    default_role(people, "advanced")
    assert send(client, app, "p1").status_code == 201


@pytest.mark.parametrize("setup", ["block", "block_back", "cooldown", "closed", "not_discoverable"])
def test_out_of_reach_looks_like_unknown(client, app, people, setup):
    db = people
    if setup == "block":
        db.blocks.insert_one(Block(_id="b", blocker="me", blocked="them").to_bson())
    elif setup == "block_back":
        db.blocks.insert_one(Block(_id="b", blocker="them", blocked="me").to_bson())
    elif setup == "cooldown":
        db.cooldowns.insert_one(Cooldown(users=["me", "them"], cause="declined").to_bson())
    elif setup == "closed":
        db.profiles.update_one({"_id": "them"}, {"$set": {"social.invites_from": "nobody"}})
    else:
        db.profiles.update_one({"_id": "them"}, {"$set": {"social.discoverable": False}})
    res = send(client, app, "them")
    assert res.status_code == 404 and res.get_json()["code"] == "NOT_FOUND"
    assert db.invites.count_documents({"pair_key": pair_key("me", "them")}) == 0


def test_bad_refs_and_ineligible_sender(client, app, people):
    db = people
    assert client.post("/social/invites", headers=auth("me"),
                       json={"candidate_ref": "forged", "preset_id": "mentor"}).status_code == 404
    other_ref = ref(app, "p1", "them")                                    # someone else's card ref
    assert client.post("/social/invites", headers=auth("me"),
                       json={"candidate_ref": other_ref, "preset_id": "mentor"}).status_code == 404
    db.profiles.update_one({"_id": "me"}, {"$set": {"social.discoverable": False}})
    assert send(client, app, "them").get_json()["code"] == "NOT_DISCOVERABLE"
    db.users.update_one({"_id": "me"}, {"$set": {"social_suspended_until": dt.datetime.utcnow() + dt.timedelta(days=3)}})
    db.profiles.update_one({"_id": "me"}, {"$set": {"social.discoverable": True}})
    assert send(client, app, "them").status_code == 403


def test_presets_and_notice_are_localized():
    for lang in ("en", "ru", "es"):
        common = json.loads((LOCALES / lang / "common.json").read_text())
        presets = common["community"]["invite_presets"]
        assert set(presets) == set(PRESETS), lang
        assert all(0 < len(text) <= 200 for text in presets.values())
        assert common["inbox"]["codes"]["invite_received"]
