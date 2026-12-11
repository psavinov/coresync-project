"""Own profile API (I-05.04)."""
import datetime as dt

from freezegun import freeze_time

from helpers import body
from util.profiles import ensure_profile


def setup_profile(db, user_id="u1", handle=None):
    profile, _ = ensure_profile(db, db.users.find_one({"_id": user_id}))
    if handle:
        db.profiles.update_one({"_id": user_id}, {"$set": {"handle": handle, "handle_lc": handle.lower()}})
    return profile


def test_get_creates_a_missing_profile_and_returns_the_self_view(client, db, headers):
    resp = client.get("/users/u1/profile", headers=headers)
    assert resp.status_code == 200
    data = body(resp)
    assert data["id"] == "u1" and data["social"]["discoverable"] is False and "handle_lc" not in data
    assert db.profiles.count_documents({"_id": "u1"}) == 1
    assert client.get("/users/u1/profile").status_code == 401


def test_patch_merges_nested_fields_and_validates(client, db, headers):
    setup_profile(db)
    resp = client.patch("/users/u1/profile", headers=headers, json={
        "display_name": "Ada L.", "bio": "Building engines", "pronouns": "she/her", "intents": ["mentor"],
        "languages": ["EN", "es"], "country": "gb", "social": {"show": {"city": True}}, "notify": {"email_digest": "off"}})
    assert resp.status_code == 200, body(resp)
    data = body(resp)
    assert data["display_name"] == "Ada L." and data["languages"] == ["en", "es"] and data["country"] == "GB"
    assert data["social"]["show"] == {"values": True, "goals_categories": True, "life_stage": True, "city": True,
                                      "age_bracket": False, "bio": True}
    assert data["notify"] == {"invites": True, "messages": True, "email_digest": "off"}
    for bad in ({"bio": "x" * 161}, {"intents": ["spy"]}, {"derived": {"streak_days": 99}}, {"password": "x"},
                {"display_name": None}, {"social": {"discoverable": True}}, {"intents": ["mentor", "mentor"]}):
        resp = client.patch("/users/u1/profile", headers=headers, json=bad)
        assert resp.status_code == 400 and body(resp)["code"] == "VALIDATION_ERROR", bad
    assert db.profiles.find_one({"_id": "u1"})["derived"]["streak_days"] == 0


def test_bio_is_trimmed_cleared_and_filtered_like_an_invite(client, db, headers):
    """B-044: the bio is shown to strangers on the card, so it follows the invite rules."""
    setup_profile(db)
    resp = client.patch("/users/u1/profile", headers=headers, json={"bio": "  Runner, dad, learning Spanish  "})
    assert resp.status_code == 200 and body(resp)["bio"] == "Runner, dad, learning Spanish"
    for bad in ("Write me at ann@example.com", "you f@ggot"):
        resp = client.patch("/users/u1/profile", headers=headers, json={"bio": bad})
        assert resp.status_code == 400 and body(resp)["fields"][0]["field"] == "bio", bad
    assert db.profiles.find_one({"_id": "u1"})["bio"] == "Runner, dad, learning Spanish"
    resp = client.patch("/users/u1/profile", headers=headers, json={"bio": "   "})
    assert resp.status_code == 200 and body(resp)["bio"] is None


def test_handle_rules(client, db, headers, other_user):
    setup_profile(db)
    setup_profile(db, "u2", handle="taken")
    with freeze_time("2024-05-01"):
        assert body(client.patch("/users/u1/profile", headers=headers, json={"handle": "Taken"}))["code"] == "HANDLE_TAKEN"
        resp = client.patch("/users/u1/profile", headers=headers, json={"handle": "admin"})
        assert resp.status_code == 400                                   # reserved
        first = client.patch("/users/u1/profile", headers=headers, json={"handle": "ada"})
        assert first.status_code == 200 and body(first)["handle"] == "ada"
    with freeze_time("2024-05-20"):
        assert client.patch("/users/u1/profile", headers=headers, json={"handle": "Ada"}).status_code == 200  # case only
        soon = client.patch("/users/u1/profile", headers=headers, json={"handle": "ada2"})
        assert soon.status_code == 429 and body(soon)["code"] == "HANDLE_CHANGE_TOO_SOON"
        assert body(soon)["retry_after"] == "2024-05-31T00:00:00"
    with freeze_time("2024-06-01"):
        assert body(client.patch("/users/u1/profile", headers=headers, json={"handle": "ada2"}))["handle"] == "ada2"
    assert db.profiles.find_one({"_id": "u1"})["handle_changed_at"] == dt.datetime(2024, 6, 1)


def test_handle_conflict_is_409(client, db, headers, other_user):
    setup_profile(db)
    setup_profile(db, "u2", handle="busy")
    resp = client.patch("/users/u1/profile", headers=headers, json={"handle": "busy"})
    assert resp.status_code == 409 and body(resp)["code"] == "HANDLE_TAKEN"


def test_other_users_profile_is_forbidden(client, db, headers, other_user):
    assert client.get("/users/u2/profile", headers=headers).status_code == 403
    assert client.patch("/users/u2/profile", headers=headers, json={"bio": "x"}).status_code == 403


def test_safety_tips_seen_is_saved_once_per_user(client, db, headers):
    """I-06.23: the Community safety panel's dismissal lives on the profile, so it shows once on every device."""
    assert client.get("/users/u1/profile", headers=headers).get_json()["social"]["safety_tips_seen"] is False
    resp = client.patch("/users/u1/profile", headers=headers, json={"social": {"safety_tips_seen": True}})
    assert resp.status_code == 200 and resp.get_json()["social"]["safety_tips_seen"] is True
    assert db.profiles.find_one({"_id": "u1"})["social"]["safety_tips_seen"] is True
