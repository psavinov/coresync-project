"""Delete account with full cascade (I-05.09)."""
import datetime as dt
import json

from analytics.tracking import actor_for
from helpers import action_doc, body, goal_doc, value_doc
from util.logging_setup import user_hash
from util.profiles import ensure_profile

NOW = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)


def populate(db, app, user_id):
    secret = app.config["secret_key"]
    db.values.insert_one(value_doc(user_id, f"v-{user_id}"))
    db.goals.insert_one(goal_doc(user_id, f"g-{user_id}", value_id=f"v-{user_id}"))
    db.actions.insert_one(action_doc(user_id, f"a-{user_id}", goal_id=f"g-{user_id}", value_id=f"v-{user_id}"))
    ensure_profile(db, db.users.find_one({"_id": user_id}))
    for name in ("action_logs", "entity_changes", "reminder_skips", "reminder_schedule", "deliveries", "consents",
                 "sessions", "email_tokens", "login_devices", "schedules", "reports"):
        db[name].insert_one({"user_id": user_id, "at": NOW, "expires_at": NOW + dt.timedelta(days=1),
                             "kind": f"k-{name}-{user_id}", "action_id": f"a-{user_id}",
                             "notification_id": f"n-{user_id}", "channel": "email",
                             "occurrence_date": "2024-05-01"})
    salt = db.analytics_salts.find_one({"_id": "p1"}) or {"_id": "p1", "secret": "salt-secret", "expires_at": NOW + dt.timedelta(days=30)}
    db.analytics_salts.replace_one({"_id": "p1"}, salt, upsert=True)
    db.events.insert_one({"name": "goal_created", "actor": actor_for(user_id, salt["secret"]), "ts": NOW})
    db.error_events.insert_one({"_id": f"fingerprint-{user_id[::-1]}", "count": 1, "expires_at": NOW + dt.timedelta(days=30),
                                "last": {"route": "/x", "user": user_hash(user_id, secret)}})


def test_no_documents_with_the_user_id_remain(app, client, db, headers, other_user):
    populate(db, app, "u1")
    populate(db, app, "u2")
    resp = client.delete("/users/u1", headers=headers, json={"password": "secret123"})
    assert resp.status_code == 200, body(resp)
    secret = app.config["secret_key"]
    for name in db.list_collection_names():
        for doc in db[name].find():
            text = json.dumps(doc, default=str)
            assert '"u1"' not in text and "-u1" not in text, (name, doc)
    assert db.events.count_documents({"actor": actor_for("u1", "salt-secret")}) == 0
    assert db.error_events.count_documents({"last.user": user_hash("u1", secret)}) == 0
    # the other user is untouched
    assert db.values.count_documents({"user_id": "u2"}) == 1 and db.profiles.count_documents({"_id": "u2"}) == 1
    assert db.events.count_documents({"actor": actor_for("u2", "salt-secret")}) == 1
    assert db.error_events.find_one({"_id": "fingerprint-2u"})["last"]["user"] == user_hash("u2", secret)


def test_deletion_needs_re_authentication(client, db, headers):
    assert body(client.delete("/users/u1", headers=headers))["code"] == "WRONG_PASSWORD"
    assert body(client.delete("/users/u1", headers=headers, json={"password": "nope"}))["code"] == "WRONG_PASSWORD"
    assert db.users.count_documents({"_id": "u1"}) == 1
    db.users.update_one({"_id": "u1"}, {"$unset": {"password": ""}})          # Google-only account
    assert body(client.delete("/users/u1", headers=headers, json={}))["code"] == "CONFIRMATION_MISMATCH"
    assert body(client.delete("/users/u1", headers=headers, json={"confirm_email": "x@y.z"}))["code"] == "CONFIRMATION_MISMATCH"
    assert client.delete("/users/u1", headers=headers, json={"confirm_email": " User@Example.com "}).status_code == 200
    assert db.users.count_documents({"_id": "u1"}) == 0


def test_cannot_delete_someone_else(client, headers, other_user):
    assert client.delete("/users/u2", headers=headers, json={"password": "secret123"}).status_code == 403
