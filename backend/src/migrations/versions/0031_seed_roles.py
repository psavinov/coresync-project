"""Seed the built-in roles and RBAC settings (I-07.04, plans/07 §7.8). Idempotent; admin edits are kept."""
from rbac.seed import seed


def up(db):
    seed(db)


def down(db):
    """Roles may hold admin edits and assignments may point at them: leave the data in place."""
