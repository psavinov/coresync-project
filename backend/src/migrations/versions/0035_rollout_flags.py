"""Rollout flags for shipped features (I-14.09): sse, canvas_map, report_v2 on; social dark. Existing flags untouched."""
from flags.rollout import seed


def up(db):
    seed(db)


def down(db):
    """Flags are operational data: leave them."""
