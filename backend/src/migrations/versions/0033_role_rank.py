"""Re-run the role seed for the new `rank` field (I-07.13): tier order used for "Available on Advanced" hints.
Seed-owned roles follow the matrix; admin-edited roles only gain a missing `rank`. Idempotent."""
from rbac.seed import seed


def up(db):
    seed(db)


def down(db):
    """Leave role data in place (it may hold admin edits)."""
