"""I-14.18: 0072 drops the experiments leftovers, but never data."""
import importlib


M = importlib.import_module("migrations.versions.0072_remove_experiments")


def test_empty_collection_and_view_go(db):
    for name in ("experiments", "metrics_view_experiments"):
        db.create_collection(name)
    M.up(db)
    M.up(db)
    assert not {"experiments", "metrics_view_experiments"} & set(db.list_collection_names())
    M.down(db)


def test_a_defined_experiment_stays(db):
    db.experiments.insert_one({"_id": "old", "status": "stopped"})
    M.up(db)
    assert db.experiments.count_documents({}) == 1
