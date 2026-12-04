"""Block and unblock (I-06.15): the full guarantee, end to end."""
import datetime as dt

import pytest

from conftest import auth, insert_user
from social.matching import recompute_for
from social.models import Contact, Conversation, Invite
from social.refs import make_ref
from social.rules import can_invite, can_message, can_see
from util.profiles import ensure_profile

VALUES = ["family", "health", "growth"]


def member(db, uid):
    insert_user(db, user_id=uid, email=f"{uid}@x.io", date_of_birth=dt.datetime(1990, 1, 1), email_verified=True,
                create_date=dt.datetime(2026, 1, 1), last_active_at=dt.datetime.utcnow())
    ensure_profile(db, db.users.find_one({"_id": uid}))
    db.profiles.update_one({"_id": uid}, {"$set": {
        "handle": f"{uid}_h", "handle_lc": f"{uid}_h", "languages": ["en"], "country": "ES",
        "social.discoverable": True, "social.consent_matching_values.granted": True, "derived.top_values": VALUES}})
    db["values"].insert_many([{"_id": f"{uid}-{k}", "user_id": uid, "title": k, "template_key": k, "weight": 3,
                               "archived_at": None} for k in VALUES])


@pytest.fixture
def pair(app, db):
    for uid in ("me", "them", "other"):
        member(db, uid)
    with app.app_context():
        recompute_for(db, "me")
    return db


def ref(app, viewer, target, kind="candidate"):
    with app.test_request_context("/"):
        return make_ref(viewer, target, kind=kind)


def candidates(db, viewer):
    return {r["candidate_id"] for r in db.match_candidates.find({"user_id": viewer})}


def test_full_block_guarantee(client, app, pair):
    db = pair
    assert "them" in candidates(db, "me") and "me" in candidates(db, "them")
    db.invites.insert_one(Invite(_id="i1", from_user="them", to_user="me", preset_id="p").to_bson())
    res = client.post("/social/blocks", headers=auth("me"), json={"user_ref": ref(app, "me", "them")})
    assert res.status_code == 201
    item = res.get_json()
    assert item["label"] and not item["was_contact"] and "them" not in str(item)
    assert db.invites.find_one({"_id": "i1"})["status"] == "blocked"
    assert db.notifications.count_documents({"user_id": "them"}) == 0      # the blocked person isn't told
    with app.app_context():
        for a, b in (("me", "them"), ("them", "me")):
            assert can_see(db, a, b).reason == "BLOCKED"
            assert can_invite(db, a, b).reason == "BLOCKED"
            assert can_message(db, a, b).reason == "BLOCKED"
        recompute_for(db, "me")
        recompute_for(db, "them")
    assert "them" not in candidates(db, "me") and "me" not in candidates(db, "them")      # never re-matched
    assert "other" in candidates(db, "me")
    again = client.post("/social/blocks", headers=auth("me"), json={"user_ref": ref(app, "me", "them", "user")})
    assert again.status_code == 200 and again.get_json()["id"] == item["id"]


def test_block_closes_contact_and_conversation(client, app, pair):
    db = pair
    db.contacts.insert_one(Contact(_id="c1", users=["me", "them"]).to_bson())
    db.conversations.insert_one(Conversation(_id="v1", contact_id="c1", participants=["me", "them"]).to_bson())
    res = client.post("/social/blocks", headers=auth("them"), json={"user_ref": ref(app, "them", "me", "user")})
    assert res.status_code == 201 and res.get_json() | {"id": None, "created_at": None} == {
        "id": None, "created_at": None, "label": "me_h", "was_contact": True}
    contact = db.contacts.find_one({"_id": "c1"})
    assert contact["active"] is False and contact["removed_by"] == "them"
    assert db.conversations.find_one({"_id": "v1"})["closed"] is True


def test_list_and_unblock_starts_a_cooldown(client, app, pair):
    db = pair
    block_id = client.post("/social/blocks", headers=auth("me"), json={"user_ref": ref(app, "me", "them")}).get_json()["id"]
    assert [b["id"] for b in client.get("/social/blocks", headers=auth("me")).get_json()["items"]] == [block_id]
    assert client.get("/social/blocks", headers=auth("them")).get_json()["items"] == []
    assert client.delete(f"/social/blocks/{block_id}", headers=auth("them")).status_code == 404     # not theirs
    assert client.delete(f"/social/blocks/{block_id}", headers=auth("me")).status_code == 204
    assert db.blocks.count_documents({}) == 0
    with app.app_context():
        assert can_see(db, "me", "them").reason == "COOLDOWN"
        recompute_for(db, "me")
    assert "them" not in candidates(db, "me")
    assert db.cooldowns.find_one({})["cause"] == "unblocked"


def test_bad_refs(client, app, pair):
    for user_ref in ("forged", ref(app, "other", "them"), ref(app, "me", "ghost")):
        assert client.post("/social/blocks", headers=auth("me"), json={"user_ref": user_ref}).status_code == 404
    assert client.post("/social/blocks", json={"user_ref": "x"}).status_code == 401
