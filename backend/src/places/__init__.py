"""City autocomplete from a local GeoNames import (I-05.15, plans/05 §5.5 `GET /places`).

Data: GeoNames `cities15000` (cities with ≥ 15 000 people, ~33k rows) and, optionally, `alternateNamesV2` for the
display name in each app language. Both are CC BY 4.0 (credit "GeoNames", https://www.geonames.org). They are
imported by `scripts/import_places.py` into `places`; nothing is fetched at runtime and the browser's geolocation is
never used.

    places {_id: "<geonameid>", name, ascii, country: "ES", admin1, population, lat, lng, tz,
            names: {en, ru, es},            # display names (GeoNames preferred / short name for that language)
            search: ["madrid", "мадрид", …], # every name, normalised (see `normalise`), for prefix search
            import_id}

Search is a prefix match on `search` (anchored, case-folded: the B-tree index serves it), best match first by
population. A full-text index wouldn't do here: text search matches whole words, not "Мад" → "Мадрид".
"""
import unicodedata

COLLECTION = "places"
LANGUAGES = ("en", "ru", "es")
MIN_QUERY = 2
MAX_QUERY = 60
MAX_RESULTS = 10


def normalise(text):
    """Lower-case, without accents on Latin letters ("Málaga" → "malaga"); Cyrillic stays Cyrillic ("Мадрид" →
    "мадрид", "Ёлкино" → "елкино")."""
    text = unicodedata.normalize("NFKD", (text or "").strip().casefold())
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return " ".join(text.replace("ё", "е").split())


def display_name(place, lang):
    return (place.get("names") or {}).get(lang) or place.get("name")
