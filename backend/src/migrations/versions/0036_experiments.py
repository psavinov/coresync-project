"""Experiments (I-14.10): the `experiments` collection, plus an index for exposure lookups in `events`."""
from db.indexes import EXPERIMENT_COLLECTIONS, drop_index


def up(db):
    existing = set(db.list_collection_names())
    for name in EXPERIMENT_COLLECTIONS:
        if name not in existing:
            db.create_collection(name)
    db.experiments.create_index([("flag", 1), ("status", 1)], name="flag_status")
    db.events.create_index([("name", 1), ("props.experiment", 1), ("ts", 1)], name="name_experiment_ts",
                           partialFilterExpression={"name": "experiment_exposed"})


def down(db):
    drop_index(db.events, "name_experiment_ts")
