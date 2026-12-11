"""City autocomplete from a local GeoNames import (I-05.15)."""
import socket
import zipfile
from pathlib import Path

import pytest

from conftest import auth, insert_user
from places import normalise
from places.importer import main, run_import

FIXTURES = Path(__file__).parent / "fixtures" / "geonames"
CITIES = FIXTURES / "cities_sample.txt"
ALT = FIXTURES / "alternate_names_sample.txt"


@pytest.fixture
def imported(db):
    return run_import(db, CITIES, ALT)


@pytest.fixture
def headers(db):
    insert_user(db, user_id="u1", email="ann@example.com", language="ru")
    return auth("u1")


def search(client, headers, **params):
    res = client.get("/places", headers=headers, query_string=params)
    assert res.status_code == 200, res.get_json()
    return res.get_json()["items"]


def test_normalise():
    assert normalise("  Málaga ") == "malaga" and normalise("Мадрид") == "мадрид" and normalise("Ёлкино") == "елкино"
    assert normalise("São  Paulo") == "sao paulo"


def test_import_counts_and_skips_non_cities(db, imported):
    assert imported == {"places": 5, "with_names": 3, "removed": 0, "dry_run": False}
    madrid = db.places.find_one({"_id": "3117735"})
    assert madrid["names"] == {"ru": "Мадрид", "es": "Madrid", "en": "Madrid"} and madrid["country"] == "ES"
    assert db.places.find_one({"_id": "524901"})["names"]["ru"] == "Москва"     # preferred beats colloquial
    assert db.places.count_documents({"_id": "9999003"}) == 0                   # a lake, not a populated place


def test_search_in_russian_returns_madrid(client, imported, headers):
    items = search(client, headers, q="Мадрид")
    assert items[0] == {"id": "3117735", "name": "Мадрид", "country": "ES", "admin1": "29", "population": 3255944}


def test_prefix_population_order_country_and_language(client, imported, headers):
    assert [p["id"] for p in search(client, headers, q="madr", lang="en")] == ["3117735", "9999002", "9999001"]
    assert [p["id"] for p in search(client, headers, q="madr", country="us")] == ["9999002"]
    assert search(client, headers, q="mosc", lang="es")[0]["name"] == "Moscú"
    assert search(client, headers, q="malaga", lang="en")[0]["name"] == "Málaga"      # accents don't matter
    assert search(client, headers, q="Мала")[0]["name"] == "Малага"                    # the account language (ru)
    assert search(client, headers, q="zzz") == []
    assert search(client, headers, q=".*") == []                                        # regex is escaped
    assert search(client, headers, q="Madri", lang="en")[0]["name"] == "Madrid"        # B-040: partial word


def test_search_without_import_says_unavailable_not_no_match(client, headers, caplog):
    """B-040: an empty `places` collection is a setup gap, so it must not read as "No matching city"."""
    res = client.get("/places", headers=headers, query_string={"q": "Madri"})
    assert res.status_code == 503 and res.get_json()["code"] == "PLACES_NOT_IMPORTED"
    assert "import GeoNames" in caplog.text


def test_validation_and_auth(client, imported, headers):
    assert client.get("/places?q=m", headers=headers).status_code == 400
    assert client.get("/places?q=mad&country=ESP", headers=headers).status_code == 400
    assert client.get("/places?q=mad").status_code == 401
    assert client.get("/places/3117735?lang=es", headers=headers).get_json()["name"] == "Madrid"
    assert client.get("/places/nope", headers=headers).status_code == 404


def test_reimport_replaces_and_removes_stale_rows(db, imported, tmp_path):
    smaller = tmp_path / "cities.txt"
    smaller.write_text("".join(line for line in CITIES.read_text(encoding="utf-8").splitlines(True)
                               if not line.startswith("9999001")), encoding="utf-8")
    result = run_import(db, smaller)
    assert result["removed"] == 1 and db.places.count_documents({}) == 4
    assert db.places.find_one({"_id": "3117735"})["names"] == {}                # no alternate-names file this time


def test_zip_input_and_cli_dry_run(db, tmp_path, capsys):
    archive = tmp_path / "cities15000.zip"
    with zipfile.ZipFile(archive, "w") as z:
        z.write(CITIES, "cities15000.txt")
    assert run_import(db, archive, dry_run=True)["places"] == 5 and db.places.count_documents({}) == 0
    assert main(["--cities", str(archive), "--dry-run"]) == 0
    assert "dry run: places=5" in capsys.readouterr().out


def test_no_network_at_runtime(client, imported, headers, monkeypatch):
    def refuse(*args, **kwargs):
        raise AssertionError("network call")
    monkeypatch.setattr(socket, "create_connection", refuse)
    monkeypatch.setattr(socket.socket, "connect", refuse)
    assert search(client, headers, q="Мадрид")[0]["id"] == "3117735"


def test_profile_city_must_exist_and_sets_the_country(client, db, imported, headers):
    res = client.patch("/users/u1/profile", headers=headers, json={"city_id": "12345"})
    assert res.status_code == 400 and res.get_json()["fields"][0]["field"] == "city_id"
    res = client.patch("/users/u1/profile", headers=headers, json={"city_id": "524901", "country": "ES"})
    assert res.status_code == 200 and db.profiles.find_one({"_id": "u1"})["country"] == "RU"
