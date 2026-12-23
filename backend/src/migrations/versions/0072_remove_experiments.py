"""The experiments module is gone (I-14.18): drop its index, the exporter's view and the `experiments` collection when it
is empty. If an experiment was ever defined, its document stays for the record; nothing reads it. Idempotent."""
from db.indexes import drop_index


def up(db):
    drop_index(db.events, "name_experiment_ts")
    names = set(db.list_collection_names())
    if "metrics_view_experiments" in names:            # a view (mongo/initdb/30-metrics-user.js): holds no data itself
        db.drop_collection("metrics_view_experiments")
    if "experiments" in names and db.experiments.find_one({}) is None:
        db.drop_collection("experiments")


def down(db):
    """Nothing to put back: 0036 creates the collection again."""
