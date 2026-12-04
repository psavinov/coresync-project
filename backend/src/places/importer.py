"""Import GeoNames cities into `places` (I-05.15). Run through `backend/scripts/import_places.py`.

    import_places.py --cities cities15000.zip [--alternate-names alternateNamesV2.zip] [--dry-run]

Files are the ones published at https://download.geonames.org/export/dump/ (download them yourself; this script makes
no network calls). `.zip` or plain `.txt` both work. Without the alternate-names file every language shows the
GeoNames name, and search still finds the names listed in the cities file's own `alternatenames` column (which
includes most Cyrillic and Spanish spellings, e.g. "Мадрид").

Re-running replaces the data: rows are upserted with a new `import_id`, then rows of earlier imports are deleted.
"""
import argparse
import csv
import io
import sys
import uuid
import zipfile
from pathlib import Path

from places import COLLECTION, LANGUAGES, normalise

# cities15000.txt columns (GeoNames "geoname" table)
GEONAMEID, NAME, ASCIINAME, ALTERNATENAMES, LAT, LNG, FCLASS, FCODE, COUNTRY = range(9)
ADMIN1, POPULATION, TIMEZONE = 10, 14, 17
# alternateNamesV2.txt columns
ALT_GEONAMEID, ALT_LANG, ALT_NAME, ALT_PREFERRED, ALT_SHORT, ALT_COLLOQUIAL, ALT_HISTORIC = 1, 2, 3, 4, 5, 6, 7
MAX_SEARCH_NAMES = 60

csv.field_size_limit(sys.maxsize)


def _lines(path):
    """Text lines of a GeoNames file, from a .zip (the member with the same stem) or a .txt."""
    path = Path(path)
    if path.suffix == ".zip":
        archive = zipfile.ZipFile(path)
        member = next((n for n in archive.namelist() if n.endswith(".txt") and not n.startswith("iso-languagecodes")),
                      None)
        if member is None:
            raise ValueError(f"{path}: no .txt inside")
        with archive.open(member) as raw:
            yield from io.TextIOWrapper(raw, encoding="utf-8")
    else:
        with open(path, encoding="utf-8") as handle:
            yield from handle


def _rows(path):
    for row in csv.reader(_lines(path), delimiter="\t", quoting=csv.QUOTE_NONE):
        if row and not row[0].startswith("#"):
            yield row


def read_cities(path):
    places = {}
    for row in _rows(path):
        if len(row) <= TIMEZONE or row[FCLASS] != "P":
            continue
        names = [row[NAME], row[ASCIINAME], *row[ALTERNATENAMES].split(",")]
        search = []
        for name in names:
            norm = normalise(name)
            if norm and norm not in search and len(norm) <= 100:
                search.append(norm)
        places[row[GEONAMEID]] = {
            "_id": row[GEONAMEID], "name": row[NAME], "ascii": row[ASCIINAME], "country": row[COUNTRY].upper(),
            "admin1": row[ADMIN1] or None, "population": int(row[POPULATION] or 0),
            "lat": float(row[LAT]), "lng": float(row[LNG]), "tz": row[TIMEZONE] or None,
            "names": {}, "search": search[:MAX_SEARCH_NAMES],
        }
    return places


def add_alternate_names(places, path, languages=LANGUAGES):
    """Display names per language: preferred beats short beats the first plain one; colloquial / historic skipped."""
    rank = {}
    for row in _rows(path):
        if len(row) <= ALT_HISTORIC:
            continue
        place = places.get(row[ALT_GEONAMEID])
        lang = row[ALT_LANG]
        if place is None or lang not in languages or row[ALT_COLLOQUIAL] == "1" or row[ALT_HISTORIC] == "1":
            continue
        score = 2 if row[ALT_PREFERRED] == "1" else 1 if row[ALT_SHORT] == "1" else 0
        key = (place["_id"], lang)
        if key not in rank or score > rank[key]:
            rank[key] = score
            place["names"][lang] = row[ALT_NAME]
        norm = normalise(row[ALT_NAME])
        if norm and norm not in place["search"] and len(place["search"]) < MAX_SEARCH_NAMES:
            place["search"].append(norm)


def run_import(db, cities_path, alternate_names_path=None, dry_run=False):
    places = read_cities(cities_path)
    if alternate_names_path:
        add_alternate_names(places, alternate_names_path)
    summary = {"places": len(places), "with_names": sum(1 for p in places.values() if p["names"])}
    if dry_run or not places:
        return {**summary, "removed": 0, "dry_run": dry_run}
    import_id = uuid.uuid4().hex
    for place in places.values():          # one upsert each: readers never see an empty or half-swapped collection
        db[COLLECTION].replace_one({"_id": place["_id"]}, {**place, "import_id": import_id}, upsert=True)
    removed = db[COLLECTION].delete_many({"import_id": {"$ne": import_id}}).deleted_count
    return {**summary, "removed": removed, "dry_run": False}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Import GeoNames cities into the places collection (I-05.15).")
    parser.add_argument("--cities", required=True, help="cities15000.zip or .txt")
    parser.add_argument("--alternate-names", help="alternateNamesV2.zip or .txt (display names in en/ru/es)")
    parser.add_argument("--dry-run", action="store_true", help="parse and count, write nothing")
    args = parser.parse_args(argv)

    from app_factory import create_app
    from db.connection import get_db
    with create_app().app_context():
        result = run_import(get_db(), args.cities, args.alternate_names, dry_run=args.dry_run)
    print(("dry run: " if result["dry_run"] else "imported: ") + ", ".join(f"{k}={v}" for k, v in result.items()
                                                                          if k != "dry_run"))
    return 0 if result["places"] else 1


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
