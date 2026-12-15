"""Beta plan limits (2026-12-15): chat and action ideas on every plan; AI drafts a day Free 3, Advanced 10, Premium 30.
Re-running the role seed updates roles still owned by the seed and leaves admin-edited ones alone. Idempotent."""
from rbac.seed import seed


def up(db):
    seed(db)


def down(db):
    """Role data may hold admin edits: leave it."""
