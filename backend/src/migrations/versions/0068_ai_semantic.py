"""Meaning-based matching in the API (I-16.12, 2026-12-21): the `ai_semantic` rollout flag (on). Re-runs the
rollout-flag seed (existing flags untouched). Idempotent."""
from flags.rollout import seed as seed_flags


def up(db):
    seed_flags(db)


def down(db):
    """Flag data may hold admin edits: leave it."""
