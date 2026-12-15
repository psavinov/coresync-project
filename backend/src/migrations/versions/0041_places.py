"""Places (I-05.15): the `places` collection (GeoNames cities, filled by scripts/import_places.py) and its indexes."""
from db.indexes import PLACE_INDEXES, create_indexes, drop_index


def up(db):
    if "places" not in set(db.list_collection_names()):
        db.create_collection("places")
    create_indexes(db, PLACE_INDEXES)


def down(db):
    for collection, _, options in PLACE_INDEXES:
        drop_index(db[collection], options["name"])
