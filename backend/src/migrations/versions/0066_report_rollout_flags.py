"""Rollout flags for the new report features (RI-002, 2026-12-16): report_simulator and report_recap, on for
everyone (free and paid). Existing flags untouched."""
from flags.rollout import seed


def up(db):
    seed(db)


def down(db):
    """Flags are operational data: leave them."""
