"""AI coaching v2 (I-16.13–16.16, 2026-12-21): the `ai.coaching` plan feature (Advanced and Premium) and the
`ai_coaching` rollout flag (on). Re-runs the role seed (adds the feature to seed-owned roles and as a missing
feature to admin-edited ones) and the rollout-flag seed (existing flags untouched). Idempotent."""
from flags.rollout import seed as seed_flags
from rbac.seed import seed as seed_roles


def up(db):
    seed_roles(db)
    seed_flags(db)


def down(db):
    """Role and flag data may hold admin edits: leave them."""
