"""Re-run the role seed for `suggestions.goals_shown` (I-07.14): seed-owned roles follow the matrix, roles an admin
edited only gain the new key. Idempotent."""
from rbac.seed import seed


def up(db):
    seed(db)


def down(db):
    """Leave role data in place (it may hold admin edits)."""
