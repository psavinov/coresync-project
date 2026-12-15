"""Chat v1 (I-06.16): messages, cursors, ETag polling, read state, closed conversations, filters, plan gate."""
import datetime as dt

import pytest

from conftest import auth, default_role, set_feature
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


def test_chat_is_on_every_plan_and_still_gated(client, chat):
    db, cid, _ = chat
    default_role(db, "free")
    assert post(client, cid, "hi").status_code == 201                                     # beta: Free chats
    set_feature(db, "free", "social.chat", {"enabled": False})
    res = post(client, cid, "hi again")
    assert res.status_code == 403 and res.get_json()["code"] == "FEATURE_NOT_AVAILABLE"
    assert client.get(f"/social/conversations/{cid}/messages", headers=auth("me")).status_code == 200


def test_badge_counts_invites_and_unread_messages_with_etag(client, app, chat):
    db, cid, _ = chat
    empty = client.get("/social/badge", headers=auth("me"))
    assert empty.get_json() == {"invites": 0, "messages": 0, "total": 0}
    post(client, cid, "first", who="them")
    post(client, cid, "second", who="them")
    res = client.get("/social/badge", headers=auth("me"))
    assert res.get_json() == {"invites": 0, "messages": 2, "total": 2}
    assert client.get("/social/badge", headers={**auth("me"), "If-None-Match": res.headers["ETag"]}).status_code == 304
    client.post(f"/social/conversations/{cid}/read", headers=auth("me"))
    assert client.get("/social/badge", headers=auth("me")).get_json()["messages"] == 0
    assert client.get("/social/badge").status_code == 401


def test_cors_preflight_allows_if_none_match_for_conditional_polls(app):
    """B-050: the SPA polls the badge/chat with `If-None-Match`; without it in the CORS allow-list the browser blocks
    every poll after the first, so counts never change until a reload."""
    with app.test_client() as c:
        pre = c.options("/api/v1/social/badge", headers={
            "Origin": "http://localhost:3000", "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "authorization,if-none-match,x-coresync-client"})
        assert "if-none-match" in pre.headers.get("Access-Control-Allow-Headers", "").lower()


def test_message_received_notifies_once_per_unread_batch(client, chat):
    db, cid, _ = chat
    notes = lambda: list(db.notifications.find({"user_id": "me", "type": "message.received"}))  # noqa: E731
    post(client, cid, "one", who="them")
    post(client, cid, "two", who="them")
    assert len(notes()) == 1
    note = notes()[0]
    assert note["i18n"] == {"code": "MESSAGE_RECEIVED", "params": {"name": note["i18n"]["params"]["name"]}}
    assert note["i18n"]["params"]["name"] and note["data"] == {"conversation_id": cid}
    client.post(f"/social/conversations/{cid}/read", headers=auth("me"))
    post(client, cid, "three", who="them")
    assert len(notes()) == 2
    assert not list(db.notifications.find({"user_id": "them", "type": "message.received"}))


def test_live_chat_events_reach_both_users_across_processes(client, app, chat):
    """I-06.26: the API process publishes, an events process on the same Redis receives within a second."""
    import time

    import fakeredis

    from util.pubsub import RedisPubSub, set_pubsub

    db, cid, _ = chat
    server = fakeredis.FakeServer()
    api_bus = RedisPubSub(fakeredis.FakeRedis(server=server))            # this API process
    events_bus = RedisPubSub(fakeredis.FakeRedis(server=server))         # the events process
    sub = events_bus.subscribe("user:*")
    set_pubsub(app, api_bus)
    try:
        sent_at = time.time()
        mid = post(client, cid, "Live?").get_json()["id"]
        got = {}
        while len(got) < 2 and time.time() - sent_at < 1.0:
            msg = sub.get(timeout=0.2)
            if msg and msg["data"]["event"] == "chat.message":
                got[msg["channel"]] = msg["data"]["data"]
        assert time.time() - sent_at < 1.0
        assert got == {"user:them": {"conversation_id": cid, "id": mid}, "user:me": {"conversation_id": cid, "id": mid}}
        assert all("body" not in d for d in got.values())                 # text never goes over pub/sub

        client.post(f"/social/conversations/{cid}/read", headers=auth("them"))
        msg = sub.get(timeout=1.0)
        while msg and msg["data"]["event"] != "chat.read":
            msg = sub.get(timeout=1.0)
        assert msg["channel"] == "user:me" and msg["data"]["data"] == {"conversation_id": cid}
        client.post(f"/social/conversations/{cid}/read", headers=auth("them"))   # nothing new read: no event
        assert sub.get(timeout=0.2) is None
    finally:
        sub.close()
        set_pubsub(app, None)
