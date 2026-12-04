"""Card preview (I-05.17): the anonymous projection, with a draft applied, nothing stored."""
import pytest

from conftest import auth, insert_user
from db.serializers import anonymous_card
from util.profiles import ensure_profile


@pytest.fixture
def ann(db):
    insert_user(db, user_id="u1", email="ann@example.com", language="es")
    ensure_profile(db, db.users.find_one({"_id": "u1"}))
    db.profiles.update_one({"_id": "u1"}, {"$set": {
        "display_name": "Ann Example", "handle": "ann", "handle_lc": "ann", "bio": "Hi", "intents": ["mentor"],
        "derived.top_values": ["family"], "derived.age_bracket": "35-44"}})
    db.value_templates.insert_one({"_id": "family", "i18n": {"en": {"title": "Family"}, "es": {"title": "Familia"}}})
    db.places.insert_many([{"_id": "1", "name": "Madrid", "names": {"es": "Madrid"}, "country": "ES"},
                           {"_id": "2", "name": "Big City", "country": "ES"}])
    db.profiles.insert_many([{"_id": f"p{i}", "handle_lc": f"p{i}", "city_id": "2", "social": {"discoverable": True}}
                             for i in range(20)])
    return auth("u1")


def test_preview_matches_the_server_projection(client, db, ann):
    res = client.post("/users/u1/profile/preview", headers=ann, json={})
    assert res.status_code == 200
    data = res.get_json()
    stored = db.profiles.find_one({"_id": "u1"})
    expected = anonymous_card(stored, "preview", city_counts={})
    assert data["card"] == {k: (v.isoformat() if hasattr(v, "isoformat") else v) for k, v in expected.items()}
    for secret in ("Ann Example", "ann", "u1"):
        assert secret not in str(data["card"])
    assert data["labels"]["top_values"] == {"family": "Familia"}            # in the account language
    assert data["alias"] and data["alias"] == client.post("/users/u1/profile/preview", headers=ann).get_json()["alias"]


def test_draft_is_applied_but_not_stored(client, db, ann):
    draft = {"intents": ["discussion"], "social": {"show": {"bio": False, "age_bracket": True}}}
    card = client.post("/users/u1/profile/preview", headers=ann, json=draft).get_json()["card"]
    assert card["intents"] == ["discussion"] and "bio" not in card and card["age_bracket"] == "35-44"
    assert db.profiles.find_one({"_id": "u1"})["intents"] == ["mentor"]


def test_city_shows_only_when_allowed_and_common_enough(client, ann):
    small = client.post("/users/u1/profile/preview", headers=ann,
                        json={"city_id": "1", "social": {"show": {"city": True}}}).get_json()
    assert small["card"]["country"] == "ES" and small["card"]["city_id"] is None and small["city_generalised"]
    big = client.post("/users/u1/profile/preview", headers=ann,
                      json={"city_id": "2", "social": {"show": {"city": True}}}).get_json()
    assert big["card"]["city_id"] == "2" and big["labels"]["city"] == "Big City" and not big["city_generalised"]
    hidden = client.post("/users/u1/profile/preview", headers=ann, json={"city_id": "2"}).get_json()
    assert "city_id" not in hidden["card"] and not hidden["city_generalised"]


def test_preview_validates_and_is_private(client, db, ann):
    assert client.post("/users/u1/profile/preview", headers=ann, json={"intents": ["nope"]}).status_code == 400
    insert_user(db, user_id="u2", email="bob@example.com")
    assert client.post("/users/u1/profile/preview", headers=auth("u2"), json={}).status_code in (403, 404)
