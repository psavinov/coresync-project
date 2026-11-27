"""Inbox REST API (I-08.04)."""
import pytest

from helpers import body, unstamped
from notifications.service import notify
from util.pubsub import InProcessPubSub, set_pubsub


@pytest.fixture
def bus(app):
    bus = InProcessPubSub()
    set_pubsub(app, bus)
    yield bus
    set_pubsub(app, None)


def make(app, n, user_id="u1"):
    with app.app_context():
        return [notify(user_id, "system.notice", "NOTICE", {"n": i})["_id"] for i in range(n)]


def test_list_pages_and_unread_filter(app, client, db, headers, bus):
    ids = make(app, 5)
    make(app, 2, "u2")
    first = body(client.get("/users/u1/inbox?limit=2", headers=headers))
    assert [i["id"] for i in first["items"]] == ids[:-3:-1] and first["next_before"] == ids[3]
    rest = body(client.get(f"/users/u1/inbox?before={first['next_before']}&limit=10", headers=headers))
    assert [i["id"] for i in rest["items"]] == ids[2::-1] and rest["next_before"] is None
    assert set(first["items"][0]) == {"id", "type", "i18n", "data", "priority", "created_at", "read_at"}
    client.post(f"/users/u1/inbox/{ids[4]}/read", headers=headers)
    unread = body(client.get("/users/u1/inbox?unread=true", headers=headers))["items"]
    assert ids[4] not in [i["id"] for i in unread] and len(unread) == 4


def test_mark_read_publishes_notification_read(app, client, db, headers, bus):
    ids = make(app, 3)
    sub = bus.subscribe("user:u1")
    assert body(client.get("/users/u1/inbox/unread-count", headers=headers)) == {"unread": 3}
    resp = body(client.post(f"/users/u1/inbox/{ids[0]}/read", headers=headers))
    assert resp["read_at"] and resp["unread"] == 2
    assert unstamped(sub.get(timeout=1)["data"]) == {"event": "notification.read", "data": {"id": ids[0], "unread": 2}}
    assert body(client.post("/users/u1/inbox/read-all", headers=headers)) == {"marked": 2, "unread": 0}
    assert sub.get(timeout=1)["data"]["event"] == "notification.read_all"
    assert body(client.get("/users/u1/inbox/unread-count", headers=headers)) == {"unread": 0}


def test_other_users_notifications_are_not_reachable(app, client, db, headers, other_user, bus):
    theirs = make(app, 1, "u2")[0]
    assert client.post(f"/users/u1/inbox/{theirs}/read", headers=headers).status_code == 404
    assert client.get("/users/u2/inbox", headers=headers).status_code == 403
    assert client.get("/users/u1/inbox").status_code == 401


def test_timestamps_are_utc_with_designator(app, client, db, headers, bus):
    """B-013: without `Z` browsers read the naive UTC time as local ("1 hour ago" in Madrid)."""
    import datetime
    from util.time_util import iso_utc
    make(app, 1)
    item = body(client.get("/users/u1/inbox", headers=headers))["items"][0]
    assert item["created_at"].endswith("Z") and item["read_at"] is None
    stamp = datetime.datetime.fromisoformat(item["created_at"].replace("Z", "+00:00"))
    assert abs((datetime.datetime.now(datetime.timezone.utc) - stamp).total_seconds()) < 60
    client.post(f"/users/u1/inbox/{item['id']}/read", headers=headers)
    read = body(client.get("/users/u1/inbox", headers=headers))["items"][0]
    assert read["read_at"].endswith("Z")
    aware = datetime.datetime(2026, 11, 27, 17, 0, tzinfo=datetime.timezone(datetime.timedelta(hours=1)))
    assert iso_utc(aware) == "2026-11-27T16:00:00Z" and iso_utc(None) is None
