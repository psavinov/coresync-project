"""Weekly snapshots (I-02.21): at most one per user and local week (`reports.week`, partial unique index)."""
from db.indexes import create_indexes, drop_index

SPEC = [("reports", [("user_id", 1), ("week", 1)],
         {"unique": True, "partialFilterExpression": {"week": {"$type": "string"}}, "name": "uniq_user_week"})]


def up(db):
    create_indexes(db, SPEC)


def down(db):
    drop_index(db.reports, "uniq_user_week")
