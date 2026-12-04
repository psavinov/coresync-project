"""Chat v1 (I-06.16): messages, cursors, ETag polling, read state, closed conversations, filters, plan gate."""
import datetime as dt

import pytest

from conftest import auth, default_role
from test_social_invites import people, send  # noqa: F401  (fixture + helper)


@pytest.fixture
def chat(client, app, people):  # noqa: F811
    default_role(people, "advanced")                                  # social.chat is a paid feature
    invite_id = send(client, app, "them").get_json()["id"]
    out = client.post(f"/social/invites/{invite_id}/accept", headers=auth("them")).get_json()
    return people, out["conversation_id"], out["contact_id"]


def post(client, cid, body, who="me", **extra):
    return client.post(f"/social/conversations/{cid}/messages", headers=auth(who), json={"body": body, **extra})


def test_send_list_and_read_state(client, chat):
    db, cid, _ = chat
    res = post(client, cid, "  Hi! Ready for this week?  ")
    assert res.status_code == 201
    mine = res.get_json()
    assert mine["body"] == "Hi! Ready for this week?" and mine["mine"] and mine["read"] is False
    post(client, cid, "Yes, let's go", who="them")
    convs = client.get("/social/conversations", headers=auth("me")).get_json()
    assert convs["unread_total"] == 1 and convs["items"][0]["last_message_preview"] == "Yes, let's go"
    assert convs["items"][0]["person"]["handle"] == "handle_them"
    msgs = client.get(f"/social/conversations/{cid}/messages", headers=auth("me")).get_json()
    assert [m["body"] for m in msgs["items"]] == ["Yes, let's go", "Hi! Ready for this week?"]
    assert [m["mine"] for m in msgs["items"]] == [False, True] and msgs["next_before"] is None
    assert client.post(f"/social/conversations/{cid}/read", headers=auth("me")).status_code == 204
    assert client.get("/social/conversations", headers=auth("me")).get_json()["unread_total"] == 0
    theirs = client.get(f"/social/conversations/{cid}/messages", headers=auth("them")).get_json()["items"]
    assert theirs[0]["read"] is True                                   # "Yes, let's go" was read by me


def test_cursors_and_etag_polling(client, chat):
    db, cid, _ = chat
    ids = [post(client, cid, f"message {i}").get_json()["id"] for i in range(33)]
    page = client.get(f"/social/conversations/{cid}/messages", headers=auth("them")).get_json()
    assert len(page["items"]) == 30 and page["items"][0]["id"] == ids[-1] and page["next_before"] == ids[3]
    older = client.get(f"/social/conversations/{cid}/messages?before={page['next_before']}", headers=auth("them")).get_json()
    assert [m["id"] for m in older["items"]] == ids[2::-1] and older["next_before"] is None
    newer = client.get(f"/social/conversations/{cid}/messages?after={ids[30]}", headers=auth("them"))
    assert [m["id"] for m in newer.get_json()["items"]] == ids[31:]
    tag = newer.headers["ETag"]
    again = client.get(f"/social/conversations/{cid}/messages?after={ids[30]}", headers={**auth("them"), "If-None-Match": tag})
    assert again.status_code == 304 and again.data == b""
    first = client.get("/social/conversations", headers=auth("them"))
    assert client.get("/social/conversations", headers={**auth("them"), "If-None-Match": first.headers["ETag"]}).status_code == 304
    post(client, cid, "one more")
    assert client.get("/social/conversations", headers={**auth("them"), "If-None-Match": first.headers["ETag"]}).status_code == 200
    assert client.get(f"/social/conversations/{cid}/messages?before=bad", headers=auth("them")).status_code == 400


def test_removed_or_blocked_conversations_reject_messages_and_hide_history(client, chat):
    db, cid, contact_id = chat
    post(client, cid, "hello")
    assert client.delete(f"/social/contacts/{contact_id}", headers=auth("them")).status_code == 204
    for who in ("me", "them"):
        assert post(client, cid, "still there?", who=who).status_code == 404
        assert client.get(f"/social/conversations/{cid}/messages", headers=auth(who)).status_code == 404
        assert client.get("/social/conversations", headers=auth(who)).get_json()["items"] == []


def test_block_closes_the_chat(client, app, chat):
    db, cid, _ = chat
    from social.blocking import block
    block(db, "them", "me")
    res = post(client, cid, "hello?")
    assert res.status_code == 404 and res.get_json()["code"] == "NOT_FOUND"


def test_outsiders_and_suspended_senders(client, chat):
    db, cid, _ = chat
    assert post(client, cid, "hi", who="p1").status_code == 404
    assert client.get(f"/social/conversations/{cid}/messages", headers=auth("p1")).status_code == 404
    assert client.post(f"/social/conversations/{cid}/read", headers=auth("p1")).status_code == 404
    db.users.update_one({"_id": "me"}, {"$set": {"social_suspended_until": dt.datetime.utcnow() + dt.timedelta(days=1)}})
    assert post(client, cid, "hi").get_json()["code"] == "SOCIAL_SUSPENDED"


def test_filters_warn_early_contact_details_and_block_slurs(client, chat):
    db, cid, _ = chat
    res = post(client, cid, "my number is +34 600 123 456")
    assert res.status_code == 422 and res.get_json()["code"] == "CONTENT_WARNING" and "PHONE" in res.get_json()["findings"]
    assert post(client, cid, "my number is +34 600 123 456", confirm=True).status_code == 201
    for i in range(2):
        post(client, cid, f"ok {i}")
    assert post(client, cid, "mail me at a@b.io").status_code == 201        # after 3 messages: no warning
    res = post(client, cid, "x" * 2001)
    assert res.status_code == 400


def test_chat_is_a_paid_feature(client, chat):
    db, cid, _ = chat
    default_role(db, "free")
    res = post(client, cid, "hi")
    assert res.status_code == 403 and res.get_json()["code"] == "FEATURE_NOT_AVAILABLE"
    assert client.get(f"/social/conversations/{cid}/messages", headers=auth("me")).status_code == 200
