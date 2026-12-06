"""AI quotas and kill switch (I-16.04): the role seed gains `ai.requests_per_day` (Premium 20, Advanced 3, Free 0)
and the `ai_kill_switch` flag is created, off. Idempotent."""
from ai.access import seed_flag
from rbac.seed import seed


def up(db):
    seed(db)
    seed_flag(db)


def down(db):
    """Role data may hold admin edits and flags are operational data: leave both."""
