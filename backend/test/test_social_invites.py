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
from social.rules import can_invite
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
    with app.app_context():
        digest = fingerprint(text)
    for i in range(4):
        db.content_fingerprints.insert_one({"user_id": "me", "hash": digest, "recipient": f"x{i}",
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
        assert common["inbox"]["codes"]["invite_received"] and common["inbox"]["codes"]["invite_accepted"]


# --- boxes and responses (I-06.12) --------------------------------------------------------------------------------------

IDENTITY = ("handle_me", "Name me", "me@x.io")


def test_received_box_is_anonymous_until_accept_then_both_revealed(client, app, people):
    db = people
    invite_id = send(client, app, "them").get_json()["id"]
    box = client.get("/social/invites?box=received", headers=auth("them")).get_json()["items"]
    assert [i["id"] for i in box] == [invite_id]
    item = box[0]
    assert item["preset_id"] == "accountability" and item["from"]["alias"] and item["from"]["card_id"]
    raw = json.dumps(box)
    assert not any(s in raw for s in IDENTITY) and '"me"' not in raw and "display_name" not in raw
    sent = client.get("/social/invites?box=sent", headers=auth("me")).get_json()["items"]
    assert sent[0]["status"] == "no_response" and set(sent[0]["to"]) == {"alias"} and "handle_them" not in json.dumps(sent)

    res = client.post(f"/social/invites/{invite_id}/accept", headers=auth("them"))
    assert res.status_code == 200
    out = res.get_json()
    assert out["status"] == "accepted" and out["person"]["handle"] == "handle_me"
    contact = db.contacts.find_one({"_id": out["contact_id"]})
    assert contact["active"] and sorted(contact["users"]) == ["me", "them"] and contact["invite_id"] == invite_id
    assert db.conversations.find_one({"_id": out["conversation_id"]})["contact_id"] == out["contact_id"]
    sent = client.get("/social/invites?box=sent", headers=auth("me")).get_json()["items"]
    assert sent[0]["status"] == "accepted" and sent[0]["to"]["person"]["handle"] == "handle_them"
    assert client.get("/social/invites?box=received", headers=auth("them")).get_json()["items"] == []
    note = db.notifications.find_one({"user_id": "me", "type": "invite.accepted"})
    assert note["i18n"]["code"] == "INVITE_ACCEPTED" and note["data"]["contact_id"] == out["contact_id"]
    assert client.post(f"/social/invites/{invite_id}/accept", headers=auth("them")).status_code == 404   # once only
    assert db.contacts.count_documents({}) == 1


def test_received_card_ref_works_for_block_and_report(client, app, people):
    send(client, app, "them")
    card = client.get("/social/invites?box=received", headers=auth("them")).get_json()["items"][0]["from"]
    res = client.post("/social/blocks", headers=auth("them"), json={"user_ref": card["card_id"]})
    assert res.status_code == 201
    assert client.get("/social/invites?box=received", headers=auth("them")).get_json()["items"] == []
    sent = client.get("/social/invites?box=sent", headers=auth("me")).get_json()["items"]
    assert sent[0]["status"] == "no_response"                         # a block looks like silence


def test_decline_is_silent_and_starts_a_cooldown(client, app, people):
    db = people
    invite_id = send(client, app, "them").get_json()["id"]
    assert client.post(f"/social/invites/{invite_id}/decline", headers=auth("them")).status_code == 204
    assert db.invites.find_one({"_id": invite_id})["status"] == "declined"
    assert db.notifications.count_documents({"user_id": "me"}) == 0
    assert client.get("/social/invites?box=sent", headers=auth("me")).get_json()["items"][0]["status"] == "no_response"
    cooldown = db.cooldowns.find_one({"pair_key": pair_key("me", "them")})
    assert cooldown["cause"] == "declined" and (cooldown["until"] - cooldown["created_at"]).days == 90
    db.invites.update_one({"_id": invite_id}, {"$set": {"expires_at": dt.datetime.utcnow() - dt.timedelta(seconds=1)}})
    assert client.get("/social/invites?box=sent", headers=auth("me")).get_json()["items"][0]["status"] == "expired"


def test_withdraw_and_who_may_respond(client, app, people):
    db = people
    invite_id = send(client, app, "them").get_json()["id"]
    for path, who in (("accept", "me"), ("decline", "me"), ("withdraw", "them"), ("accept", "p1")):
        assert client.post(f"/social/invites/{invite_id}/{path}", headers=auth(who)).status_code == 404, (path, who)
    assert client.post("/social/invites/nope/accept", headers=auth("them")).status_code == 404
    assert client.post(f"/social/invites/{invite_id}/withdraw", headers=auth("me")).status_code == 204
    assert db.invites.find_one({"_id": invite_id})["status"] == "withdrawn"
    assert client.get("/social/invites?box=sent", headers=auth("me")).get_json()["items"] == []
    assert client.get("/social/invites?box=received", headers=auth("them")).get_json()["items"] == []
    assert db.cooldowns.count_documents({}) == 0
    assert client.post(f"/social/invites/{invite_id}/accept", headers=auth("them")).status_code == 404


def test_withdrawn_invite_puts_the_pair_back_in_both_discover_lists(client, app, people):
    """B-049: sending purges the pair from both lists; withdrawing frees it, so both see each other again at once."""
    db = people
    invite_id = send(client, app, "them").get_json()["id"]
    assert db.match_candidates.count_documents({"user_id": "me", "candidate_id": "them"}) == 0
    assert client.post(f"/social/invites/{invite_id}/withdraw", headers=auth("me")).status_code == 204
    assert db.match_candidates.count_documents({"user_id": "me", "candidate_id": "them"}) == 1
    assert db.match_candidates.count_documents({"user_id": "them", "candidate_id": "me"}) == 1
    cards = client.get("/social/matches", headers=auth("me")).get_json()["items"]
    assert len(cards) == db.match_candidates.count_documents({"user_id": "me"})
    assert can_invite(db, "me", "them")          # and may be invited again (the weekly limit still counts it)


def test_withdrawing_a_declined_invite_looks_the_same_and_keeps_the_cooldown(client, app, people):
    db = people
    invite_id = send(client, app, "them").get_json()["id"]
    client.post(f"/social/invites/{invite_id}/decline", headers=auth("them"))
    assert client.post(f"/social/invites/{invite_id}/withdraw", headers=auth("me")).status_code == 204
    assert db.invites.find_one({"_id": invite_id})["status"] == "declined"
    assert client.get("/social/invites?box=sent", headers=auth("me")).get_json()["items"] == []
    assert db.cooldowns.count_documents({"pair_key": pair_key("me", "them")}) == 1
    assert db.match_candidates.count_documents({"user_id": "me", "candidate_id": "them"}) == 0   # still cooling down


def test_expired_invites_cant_be_accepted(client, app, people):
    db = people
    invite_id = send(client, app, "them").get_json()["id"]
    db.invites.update_one({"_id": invite_id}, {"$set": {"expires_at": dt.datetime.utcnow() - dt.timedelta(seconds=1)}})
    assert client.get("/social/invites?box=received", headers=auth("them")).get_json()["items"] == []
    assert client.post(f"/social/invites/{invite_id}/accept", headers=auth("them")).status_code == 404


def test_accept_respects_the_contacts_limit_and_eligibility(client, app, people):
    db = people
    invite_id = send(client, app, "them").get_json()["id"]
    from social.models import Contact
    for i in range(3):                                                  # free: 3 contacts
        db.contacts.insert_one(Contact(_id=f"c{i}", users=["them", f"x{i}"]).to_bson())
    res = client.post(f"/social/invites/{invite_id}/accept", headers=auth("them"))
    assert res.status_code == 403 and res.get_json()["feature"] == "social.max_contacts"
    db.contacts.delete_many({})
    db.users.update_one({"_id": "them"}, {"$set": {"social_suspended_until": dt.datetime.utcnow() + dt.timedelta(days=2)}})
    assert client.post(f"/social/invites/{invite_id}/accept", headers=auth("them")).get_json()["code"] == "SOCIAL_SUSPENDED"
    assert db.invites.find_one({"_id": invite_id})["status"] == "pending"


def test_unknown_box_is_rejected(client, people):
    assert client.get("/social/invites?box=all", headers=auth("me")).status_code == 400
