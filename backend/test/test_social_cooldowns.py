"""Invite expiry and cooldowns (I-06.13)."""
import datetime as dt

from conftest import auth, default_role
from social import pair_key
from social.cooldowns import expire_invites, start_cooldown
from social.models import Block, Invite
from social.rules import can_invite
from test_social_invites import people, send  # noqa: F401  (fixture + helper)

NOW = dt.datetime(2026, 12, 4, 12)


def cooldown(db, a="me", b="them"):
    return db.cooldowns.find_one({"pair_key": pair_key(a, b)})


def test_latest_end_wins_and_a_short_one_never_shortens(db):
    assert start_cooldown(db, "a", "b", "dismissed", NOW, days=30) == NOW + dt.timedelta(days=30)
    assert start_cooldown(db, "b", "a", "declined", NOW) == NOW + dt.timedelta(days=90)
    later = NOW + dt.timedelta(days=10)
    assert start_cooldown(db, "a", "b", "dismissed", later, days=30) == NOW + dt.timedelta(days=90)
    row = db.cooldowns.find_one({"pair_key": pair_key("a", "b")})
    assert row["cause"] == "declined" and db.cooldowns.count_documents({}) == 1
    assert start_cooldown(db, "a", "b", "unblocked", later) == later + dt.timedelta(days=90)


def test_expiry_job_expires_only_overdue_pending_invites(db):
    old = Invite(_id="old", from_user="a", to_user="b", preset_id="mentor", created_at=NOW - dt.timedelta(days=15))
    fresh = Invite(_id="fresh", from_user="c", to_user="d", preset_id="mentor", created_at=NOW - dt.timedelta(days=13))
    done = Invite(_id="done", from_user="e", to_user="f", preset_id="mentor", status="accepted",
                  created_at=NOW - dt.timedelta(days=20))
    db.invites.insert_many([old.to_bson(), fresh.to_bson(), done.to_bson()])
    assert expire_invites(db, NOW) == 1
    assert db.invites.find_one({"_id": "old"})["status"] == "expired"
    assert db.invites.find_one({"_id": "fresh"})["status"] == "pending"
    assert db.invites.find_one({"_id": "done"})["status"] == "accepted"
    row = db.cooldowns.find_one({"pair_key": pair_key("a", "b")})
    assert row["cause"] == "expired" and row["until"] == NOW + dt.timedelta(days=90)
    assert db.notifications.count_documents({}) == 0
    assert expire_invites(db, NOW) == 0                                       # idempotent


def test_reinvite_within_cooldown_is_rejected_after_decline_and_expiry(client, app, people):  # noqa: F811
    db = people
    first = send(client, app, "them").get_json()["id"]
    client.post(f"/social/invites/{first}/decline", headers=auth("them"))
    for sender, target in (("me", "them"), ("them", "me")):
        res = send(client, app, target, viewer=sender)
        assert res.status_code == 404 and res.get_json()["code"] == "NOT_FOUND"
    with app.app_context():
        assert can_invite(db, "me", "them").reason == "COOLDOWN"

    default_role(db, "advanced")                                              # free: 1 invite a week
    second = send(client, app, "p1").get_json()["id"]
    db.invites.update_one({"_id": second}, {"$set": {"expires_at": dt.datetime.utcnow() - dt.timedelta(minutes=1)}})
    assert expire_invites(db) == 1
    assert cooldown(db, "me", "p1")["cause"] == "expired"
    assert client.get("/social/invites?box=sent", headers=auth("me")).get_json()["items"][0]["status"] == "expired"


def test_unblock_and_dismiss_use_the_shared_rule(client, app, people):  # noqa: F811
    db = people
    db.blocks.insert_one(Block(_id="b1", blocker="me", blocked="them").to_bson())
    start_cooldown(db, "me", "them", "declined", dt.datetime.utcnow() + dt.timedelta(days=60))   # ends in 150 days
    assert client.delete("/social/blocks/b1", headers=auth("me")).status_code == 204
    row = cooldown(db)
    assert row["cause"] == "declined" and (row["until"] - dt.datetime.utcnow()).days >= 149


def test_expiry_job_is_scheduled():
    from jobs.scheduler import PERIODIC_JOBS
    crons = {actor.actor_name: cron for actor, cron in PERIODIC_JOBS}
    assert crons["expire_social_invites"] == {"minute": "*/15"}
