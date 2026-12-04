"""Per-pair aliases and k-anonymity (I-06.07)."""
import pytest

from social.alias_words import ADJECTIVES, ANIMALS
from social.aliases import K_ANONYMITY, alias_key, card_location, discoverable_city_counts, render_alias


@pytest.fixture(autouse=True)
def ctx(app):
    with app.test_request_context("/"):
        yield


def test_same_person_gets_different_aliases_for_different_viewers():
    aliases = {alias_key(f"viewer{i}", "target") for i in range(30)}
    assert len(aliases) > 25                                     # practically all different
    assert alias_key("viewer1", "target") == alias_key("viewer1", "target")      # stable per pair


def test_aliases_depend_on_the_secret(app, monkeypatch):
    before = [alias_key("v", f"t{i}") for i in range(10)]
    monkeypatch.setitem(app.config, "secret_key", "z" * 48)
    assert [alias_key("v", f"t{i}") for i in range(10)] != before


def test_no_clash_within_one_viewers_list():
    taken = set()
    for i in range(50):
        key = alias_key("viewer1", f"cand{i}", taken=taken)
        assert key not in taken
        taken.add(key)
    assert len(taken) == 50


def test_rendering_agrees_in_every_language():
    assert render_alias("curious.otter", "en") == "Curious Otter"
    assert render_alias("curious.otter", "ru") == "Любопытная выдра"
    assert render_alias("curious.otter", "es") == "Nutria curiosa"
    assert render_alias("brave.wolf", "ru") == "Смелый волк" and render_alias("brave.wolf", "es") == "Lobo valiente"
    assert render_alias("quick.eagle", "es") == "Águila rápida"
    assert render_alias("nope.otter") is None and render_alias(None) is None
    for adj in ADJECTIVES:
        for animal in ANIMALS:
            for lang in ("en", "ru", "es"):
                assert render_alias(f"{adj}.{animal}", lang)


def test_dictionary_shape():
    assert len(ADJECTIVES) == len(ANIMALS) == 40
    assert all(len(v) == 6 for v in ADJECTIVES.values()) and all(len(v) == 5 for v in ANIMALS.values())
    assert all(v[2] in "mfn" and v[4] in "mf" for v in ANIMALS.values())


def discoverable(db, n, city, show_city=True, discoverable=True, start=0):
    db.profiles.insert_many([{"_id": f"p{city}{start + i}", "country": "ES", "city_id": city, "handle_lc": f"h{city}{start + i}",
                              "social": {"discoverable": discoverable, "show": {"city": show_city}}}
                             for i in range(n)])


def test_city_generalised_to_country_below_k(db):
    discoverable(db, K_ANONYMITY, "100")
    discoverable(db, K_ANONYMITY - 1, "200")
    discoverable(db, 5, "200", discoverable=False, start=100)               # not discoverable: don't count
    counts = discoverable_city_counts(db, ["100", "200", "300", None])
    assert counts == {"100": 20, "200": 19}
    big = db.profiles.find_one({"_id": "p1000"})
    small = db.profiles.find_one({"_id": "p2000"})
    assert card_location(big, counts) == {"country": "ES", "city_id": "100"}
    assert card_location(small, counts) == {"country": "ES", "city_id": None}
    hidden = {**big, "social": {"show": {"city": False}}}
    assert card_location(hidden, counts) == {"country": "ES", "city_id": None}       # the person's own choice
    assert card_location({"country": "FR"}, counts) == {"country": "FR", "city_id": None}
    assert discoverable_city_counts(db, []) == {}
