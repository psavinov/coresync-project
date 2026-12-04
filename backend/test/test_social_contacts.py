"""Contacts list and remove (I-06.14)."""
import datetime as dt

from conftest import auth
from social import pair_key
from social.rules import can_invite, can_message
from test_social_invites import people, send  # noqa: F401  (fixture + helper)


def accepted(client, app):
    invite_id = send(client, app, "them").get_json()["id"]
    return client.post(f"/social/invites/{invite_id}/accept", headers=auth("them")).get_json()


def test_both_sides_see_each_other_revealed(client, app, people):  # noqa: F811
    out = accepted(client, app)
    mine = client.get("/social/contacts", headers=auth("me")).get_json()["items"]
    theirs = client.get("/social/contacts", headers=auth("them")).get_json()["items"]
    assert [c["id"] for c in mine] == [c["id"] for c in theirs] == [out["contact_id"]]
    assert mine[0]["person"]["handle"] == "handle_them" and theirs[0]["person"]["handle"] == "handle_me"
    assert mine[0]["conversation_id"] == out["conversation_id"] and mine[0]["user_ref"]
    assert client.get("/social/contacts", headers=auth("p1")).get_json()["items"] == []


def test_remove_closes_both_sides_silently_with_cooldown(client, app, people):  # noqa: F811
    db = people
    out = accepted(client, app)
    notes = db.notifications.count_documents({})
    assert client.delete(f"/social/contacts/{out['contact_id']}", headers=auth("p1")).status_code == 404
    assert client.delete(f"/social/contacts/{out['contact_id']}", headers=auth("them")).status_code == 204
    assert client.get("/social/contacts", headers=auth("me")).get_json()["items"] == []
    assert client.get("/social/contacts", headers=auth("them")).get_json()["items"] == []
    contact = db.contacts.find_one({"_id": out["contact_id"]})
    assert not contact["active"] and contact["removed_by"] == "them"
    assert db.conversations.find_one({"_id": out["conversation_id"]})["closed"] is True
    row = db.cooldowns.find_one({"pair_key": pair_key("me", "them")})
    assert row["cause"] == "removed" and (row["until"] - row["created_at"]) == dt.timedelta(days=90)
    assert db.notifications.count_documents({}) == notes
    with app.app_context():
        assert can_message(db, "me", "them").reason == "NOT_CONTACTS"
        assert can_invite(db, "me", "them").reason == "COOLDOWN"
    assert client.delete(f"/social/contacts/{out['contact_id']}", headers=auth("me")).status_code == 404
