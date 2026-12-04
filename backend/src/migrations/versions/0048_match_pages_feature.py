"""Re-run the role seed for `social.match_pages_per_day` (I-06.09): seed-owned roles follow the matrix, roles an
admin edited only gain the new key. Idempotent."""
from rbac.seed import seed


def up(db):
    seed(db)


def down(db):
    """Leave role data in place (it may hold admin edits)."""
