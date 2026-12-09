"""Discover API (I-06.09): anonymous cards, paging, daily page cap, dismiss; no id/handle/name leaks."""
import datetime as dt
import json

import pytest

from conftest import auth, insert_user
from social import discover
from social.matching import recompute_for
from social.rules import can_see
from util.profiles import ensure_profile

VALUES = ["family", "health", "growth"]


def member(db, uid, show_values=True):
    insert_user(db, user_id=uid, email=f"{uid}@x.io", name=f"Name {uid}", date_of_birth=dt.datetime(1990, 1, 1),
                email_verified=True, create_date=dt.datetime(2026, 1, 1), last_active_at=dt.datetime.utcnow())
    ensure_profile(db, db.users.find_one({"_id": uid}))
    db.profiles.update_one({"_id": uid}, {"$set": {
        "handle": f"handle_{uid}", "handle_lc": f"handle_{uid}", "display_name": f"Display {uid}",
        "languages": ["en"], "country": "ES", "intents": ["discussion"], "bio": "Hi there",
        "social.discoverable": True, "social.consent_matching_values.granted": True,
        "social.show.values": show_values, "derived.top_values": VALUES}})
    db["values"].insert_many([{"_id": f"{uid}-{k}", "user_id": uid, "title": k, "template_key": k, "weight": 3,
                               "archived_at": None} for k in VALUES])


@pytest.fixture
def crowd(app, db):
    member(db, "me")
    for i in range(12):
        member(db, f"p{i:02d}", show_values=i % 2 == 0)
    with app.app_context():
        recompute_for(db, "me")
    return db


def test_cards_are_anonymous_and_explained(client, crowd):
    res = client.get("/social/matches", headers=auth("me"))
    assert res.status_code == 200, res.get_json()
    body = res.get_json()
    assert len(body["items"]) == discover.PAGE_SIZE and body["next_cursor"]
    text = json.dumps(body)
    for i in range(12):
        for leak in (f"p{i:02d}\"", f"handle_p{i:02d}", f"Display p{i:02d}", f"Name p{i:02d}", f"p{i:02d}@x.io"):
            assert leak not in text
    card = body["items"][0]
    assert card["alias"] and card["card_id"] and card["why"]["badge"]
    for c in body["items"]:
        kinds = [p["kind"] for p in c["why"]["parts"]]
        assert ("values" in kinds) == ("top_values" in c)                 # shared values only if shown


def test_paging_covers_everyone_once(client, crowd):
    first = client.get("/social/matches", headers=auth("me")).get_json()
    second = client.get(f"/social/matches?cursor={first['next_cursor']}", headers=auth("me")).get_json()
    aliases = [c["alias"] for c in first["items"] + second["items"]]
    assert len(aliases) == 12 and len(set(aliases)) == 12 and second["next_cursor"] is None
    assert client.get("/social/matches?cursor=%%%", headers=auth("me")).status_code == 400


def test_daily_page_cap(client, crowd):
    for _ in range(3):
        assert client.get("/social/matches", headers=auth("me")).status_code == 200
    res = client.get("/social/matches", headers=auth("me"))
    assert res.status_code == 403 and res.get_json()["code"] == "LIMIT_REACHED"


def test_dismiss_hides_for_30_days(client, app, crowd):
    card = client.get("/social/matches", headers=auth("me")).get_json()["items"][0]
    assert client.post(f"/social/matches/{card['card_id']}/dismiss", headers=auth("me")).status_code == 204
    cooldown = crowd.cooldowns.find_one({})
    assert cooldown["cause"] == "dismissed" and dt.timedelta(days=29) < cooldown["until"] - dt.datetime.utcnow() < dt.timedelta(days=31)
    target = [u for u in cooldown["users"] if u != "me"][0]
    with app.app_context():
        assert can_see(crowd, "me", target).reason == "COOLDOWN"
    assert crowd.match_candidates.count_documents({"user_id": "me", "candidate_id": target}) == 0
    assert client.post(f"/social/matches/{card['card_id']}/dismiss", headers=auth("p00")).status_code == 404
    assert client.post("/social/matches/forged/dismiss", headers=auth("me")).status_code == 404


def test_stale_rows_hidden_on_read(client, crowd):
    crowd.profiles.update_many({"_id": {"$ne": "me"}}, {"$set": {"languages": ["ru"]}})
    assert client.get("/social/matches", headers=auth("me")).get_json()["items"] == []
    assert crowd.match_candidates.count_documents({"user_id": "me"}) < 12


def test_gate(client, crowd):
    crowd.profiles.update_one({"_id": "me"}, {"$set": {"social.discoverable": False}})
    assert client.get("/social/matches", headers=auth("me")).get_json()["code"] == "NOT_DISCOVERABLE"
    crowd.users.update_one({"_id": "me"}, {"$set": {"email_verified": False}})
    res = client.get("/social/matches", headers=auth("me"))
    assert res.status_code == 403 and res.get_json()["code"] == "EMAIL_NOT_VERIFIED"
    assert client.get("/social/matches").status_code == 401


def test_labels_name_only_values_a_card_shows(client, app, db):
    """SF-016: `labels.values` must not name shared values of candidates who hide their values."""
    db.value_templates.insert_many([{"_id": k, "i18n": {"en": {"title": k.title()}}} for k in VALUES])
    member(db, "me")
    for i in range(3):
        member(db, f"h{i}", show_values=False)
    with app.app_context():
        recompute_for(db, "me")
    body = client.get("/social/matches", headers=auth("me")).get_json()
    assert len(body["items"]) == 3 and all("top_values" not in c for c in body["items"])
    assert body["labels"]["values"] == {}
    member(db, "shown")
    with app.app_context():
        recompute_for(db, "me")
    body = client.get("/social/matches", headers=auth("me")).get_json()
    assert set(body["labels"]["values"]) == set(VALUES)                    # a card that shows them still gets labels
