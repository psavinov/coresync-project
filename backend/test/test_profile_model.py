"""`profiles` model (plans/11 I-05.01)."""
import datetime
import random

import pytest
from pydantic import ValidationError
from pymongo.errors import DuplicateKeyError

from db.model.profile import Profile, age_bracket, provisional_handle, slugify


def make(**overrides):
    data = {"_id": "u1", "display_name": "Ada", "handle": "Ada-Lovelace"}
    data.update(overrides)
    return Profile.model_validate(data)


def test_defaults_are_private():
    p = make()
    assert p.handle_lc == "ada-lovelace"
    assert p.social.discoverable is False and p.social.invites_from == "matches"
    assert p.social.consent_matching_values.granted is False
    assert p.social.show.model_dump() == {"values": True, "goals_categories": True, "life_stage": True,
                                          "city": False, "age_bracket": False, "bio": True}
    assert p.notify.model_dump() == {"invites": True, "messages": True, "email_digest": "weekly"}
    assert p.intents == [] and p.derived.streak_days == 0


def test_no_auth_fields_can_exist():
    for field in ("password", "token_version", "email", "date_of_birth"):
        with pytest.raises(ValidationError):
            make(**{field: "x"})
    assert not {"password", "token_version", "email"} & set(make().to_bson())


def test_to_bson_keeps_id_and_lowercase_handle():
    doc = make(handle="MiXed_42").to_bson()
    assert doc["_id"] == "u1" and doc["handle"] == "MiXed_42" and doc["handle_lc"] == "mixed_42"
    assert make(handle="X", handle_lc="spoofed").handle_lc == "x"     # always recomputed


@pytest.mark.parametrize("field, value", [
    ("intents", ["mentor", "astrologer"]),
    ("intents", ["mentor", "mentor"]),
    ("life_stage", "teenager"),
    ("social", {"invites_from": "everyone"}),
    ("notify", {"email_digest": "hourly"}),
    ("derived", {"age_bracket": "30-39"}),
    ("languages", ["english"]),
    ("country", "ESP"),
    ("city_id", "Madrid"),
    ("focus_areas_override", ["Has Spaces"]),
    ("social", {"show": {"phone": True}}),
])
def test_rejects_invalid_enums_and_values(field, value):
    with pytest.raises(ValidationError):
        make(**{field: value})


@pytest.mark.parametrize("field, value", [
    ("display_name", "x" * 41),
    ("display_name", "   "),
    ("bio", "x" * 161),
    ("pronouns", "x" * 21),
    ("handle", "x" * 21),
    ("avatar_key", "k" * 201),
    ("languages", ["en"] * 11),
])
def test_rejects_over_length_fields(field, value):
    with pytest.raises(ValidationError):
        make(**{field: value})


@pytest.mark.parametrize("handle", ["-ada", "ada-", "ad a", "ада", "a.b", "admin", "Support", "", "ada!"])
def test_rejects_bad_or_reserved_handles(handle):
    with pytest.raises(ValidationError):
        make(handle=handle)


@pytest.mark.parametrize("handle", ["a", "ada", "Ada_Lovelace-1815", "x" * 20])
def test_accepts_valid_handles(handle):
    assert make(handle=handle).handle == handle


def test_normalises_codes():
    p = make(languages=["EN", "es"], country="es", city_id="3117735")
    assert p.languages == ["en", "es"] and p.country == "ES"


def test_discoverable_requires_matching_consent():
    with pytest.raises(ValidationError):
        make(social={"discoverable": True})
    p = make(social={"discoverable": True, "consent_matching_values": {"granted": True, "version": "2026-11"}})
    assert p.social.discoverable


def test_age_bracket():
    today = datetime.date(2026, 11, 25)
    assert age_bracket(None) is None
    assert age_bracket(datetime.datetime(2009, 11, 26), today) == "under_18"
    assert age_bracket(datetime.datetime(2008, 11, 25), today) == "18-24"
    assert age_bracket(datetime.date(1991, 6, 1), today) == "35-44"
    assert age_bracket(datetime.date(1950, 1, 1), today) == "65+"


def test_provisional_handle_is_valid():
    rng = random.Random(1)
    for name in ("Ada Lovelace", "Дон Кихот", "Admin", "José María de la Cruz-Fernández", ""):
        handle = provisional_handle(name, rng)
        assert make(handle=handle).handle == handle
    assert slugify("José  María!") == "jose-maria"
    assert provisional_handle("Ada Lovelace", random.Random(0)).startswith("ada-lovelace-")


def test_handle_lc_index_is_unique_case_insensitively(db):
    db.profiles.insert_one(make(handle="Ada").to_bson())
    with pytest.raises(DuplicateKeyError):
        db.profiles.insert_one(make(_id="u2", handle="ADA").to_bson())
