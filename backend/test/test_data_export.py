"""Download my data (I-05.10)."""
import datetime
import io
import json
import zipfile

from conftest import auth, insert_user
from helpers import action_doc, goal_doc, value_doc
from util import data_export
from util.account_deletion import OWNED_BY_ID, OWNED_BY_USER_ID


def _zip(resp):
    assert resp.status_code == 200, resp.get_data(as_text=True)
    archive = zipfile.ZipFile(io.BytesIO(resp.data))
    return {name: archive.read(name).decode("utf-8") for name in archive.namelist()}


def _seed(db, user_id, tag):
    db.values.insert_one(value_doc(user_id, f"v-{tag}", title=f"Value {tag}"))
    db.goals.insert_one(goal_doc(user_id, f"g-{tag}", f"v-{tag}", title=f"Goal {tag}"))
    db.actions.insert_one(action_doc(user_id, f"a-{tag}", summary=f"Action {tag}"))
    db.action_logs.insert_one({"_id": f"l-{tag}", "user_id": user_id, "action_id": f"a-{tag}", "status": "done",
                               "occurrence_date": datetime.datetime(2026, 11, 1)})
    db.notifications.insert_one({"_id": f"n-{tag}", "user_id": user_id, "kind": "x", "created_at": datetime.datetime(2026, 11, 1)})
    db.reports.insert_one({"_id": f"r-{tag}", "user_id": user_id, "period": "week"})
    db.profiles.update_one({"_id": user_id}, {"$set": {"display_name": f"Profile {tag}", "handle_lc": tag}}, upsert=True)
    db.sessions.insert_one({"_id": f"s-{tag}", "user_id": user_id, "current_hash": "SECRET-HASH", "previous_hash": "OLD-HASH",
                            "user_agent": "Firefox"})
    db.email_tokens.insert_one({"_id": f"TOKEN-HASH-{tag}", "user_id": user_id, "purpose": "verify_email"})


def test_export_is_a_zip_with_every_collection_of_the_user(client, db, user, other_user, headers):
    _seed(db, "u1", "mine")
    _seed(db, "u2", "theirs")
    resp = client.get("/users/u1/export", headers=headers)
    assert resp.mimetype == "application/zip"
    assert resp.headers["Content-Disposition"].startswith('attachment; filename="coresync-data-')
    assert resp.headers["Cache-Control"] == "no-store"
    files = _zip(resp)
    expected = {"README.txt", "account.json", "analytics_events.json"} | {f"{n}.json" for n in OWNED_BY_USER_ID + OWNED_BY_ID} \
        | {"social_contacts.json", "social_messages_sent.json", "social_invites_sent.json"}           # I-06.24
    assert set(files) == expected
    assert json.loads(files["account.json"])["email"] == "user@example.com"
    assert [v["title"] for v in json.loads(files["values.json"])] == ["Value mine"]
    assert [g["title"] for g in json.loads(files["goals.json"])] == ["Goal mine"]
    assert [a["summary"] for a in json.loads(files["actions.json"])] == ["Action mine"]
    assert json.loads(files["action_logs.json"])[0]["occurrence_date"] == "2026-11-01T00:00:00"
    assert json.loads(files["profiles.json"]) == [{"_id": "u1", "display_name": "Profile mine", "handle_lc": "mine"}]
    assert "account u1" in files["README.txt"]


def test_export_never_contains_another_users_data_or_secrets(client, db, user, other_user, headers):
    _seed(db, "u1", "mine")
    _seed(db, "u2", "theirs")
    files = _zip(client.get("/users/u1/export", headers=headers))
    everything = "".join(files.values())
    for marker in ("theirs", "u2", "other@example.com"):
        assert marker not in everything
    for secret in ("SECRET-HASH", "OLD-HASH", "TOKEN-HASH", user["password"], "$2b$"):
        assert secret not in everything
    assert "password" not in json.loads(files["account.json"])
    assert json.loads(files["sessions.json"]) == [{"_id": "s-mine", "user_id": "u1", "user_agent": "Firefox"}]
    assert json.loads(files["email_tokens.json"]) == [{"user_id": "u1", "purpose": "verify_email"}]


def test_analytics_events_are_found_through_the_actor_hash(client, db, user, headers):
    from analytics.tracking import SALTS_COLLECTION, actor_for
    db[SALTS_COLLECTION].insert_one({"_id": "2026-11", "secret": "salt-1", "created_at": datetime.datetime.utcnow()})
    db.events.insert_many([{"_id": "e1", "actor": actor_for("u1", "salt-1"), "name": "goal_created"},
                           {"_id": "e2", "actor": actor_for("u2", "salt-1"), "name": "goal_created"},
                           {"_id": "e3", "actor": None, "name": "page_view"}])
    files = _zip(client.get("/users/u1/export", headers=headers))
    assert [e["_id"] for e in json.loads(files["analytics_events.json"])] == ["e1"]


def test_only_the_owner(client, db, user, other_user, headers):
    assert client.get("/users/u2/export", headers=headers).status_code == 403
    assert client.get("/users/u1/export").status_code == 401
    assert client.get("/api/v1/users/u1/export", headers=headers).status_code == 200


def test_rate_limit_three_per_hour(app, client, db, user, headers, monkeypatch):
    from util.rate_limit import EXTENSION_KEY, RateLimiter
    monkeypatch.setitem(app.config, "RATELIMIT_ENABLED", True)
    monkeypatch.setitem(app.extensions, EXTENSION_KEY, RateLimiter())
    codes = [client.get("/users/u1/export", headers=headers).status_code for _ in range(4)]
    assert codes == [200, 200, 200, 429]


def test_too_large_is_a_json_error(client, db, user, headers, monkeypatch):
    monkeypatch.setattr(data_export, "MAX_DOCUMENTS", 1)
    _seed(db, "u1", "mine")
    db.values.insert_one(value_doc("u1", "v-2"))
    resp = client.get("/users/u1/export", headers=headers)
    assert resp.status_code == 413 and resp.get_json()["code"] == "EXPORT_TOO_LARGE"


def test_a_user_with_nothing_still_gets_a_valid_export(client, db, headers):
    insert_user(db, user_id="u3", email="new@example.com")
    files = _zip(client.get("/users/u3/export", headers=auth("u3")))
    assert json.loads(files["values.json"]) == []


def test_export_contains_the_stored_avatar_image(client, db, user, headers):
    """SF-021: the picture is personal data too; it goes into the ZIP as stored."""
    from storage import get_storage
    key = "u/u1/avatar/abc.webp"
    with client.application.app_context():
        get_storage().put(key, b"RIFF-fake-webp-bytes", "image/webp")
    db.profiles.update_one({"_id": "u1"}, {"$set": {"avatar_key": key}}, upsert=True)
    archive = zipfile.ZipFile(io.BytesIO(client.get("/users/u1/export", headers=headers).data))
    assert archive.read("avatar.webp") == b"RIFF-fake-webp-bytes"
    assert "avatar.webp" in archive.read("README.txt").decode()


def test_export_without_an_avatar_or_with_a_missing_object_still_works(client, db, user, headers):
    assert "avatar.webp" not in _zip(client.get("/users/u1/export", headers=headers))
    db.profiles.update_one({"_id": "u1"}, {"$set": {"avatar_key": "u/u1/avatar/gone.webp"}}, upsert=True)
    assert "avatar.webp" not in _zip(client.get("/users/u1/export", headers=headers))
