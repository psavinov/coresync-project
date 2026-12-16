"""Report simulator (RP-04, 2026-12-16): the new `reports.simulator` feature, on every plan during the beta (RI-002
decides the split later). Re-running the role seed adds it to seed-owned roles and as a missing feature to
admin-edited ones. Idempotent."""
from rbac.seed import seed


def up(db):
    seed(db)


def down(db):
    """Role data may hold admin edits: leave it."""
