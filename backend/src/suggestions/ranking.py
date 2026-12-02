"""Ordering of goal and action suggestions (plans/03 §3.5 "Ranking v1").

Candidates come in as `(match_rank, template)`: lower `match_rank` = closer match (linked value before mapped
ones, requested level first). Ties break on popularity (higher first), then the catalogue order, then the id,
so the order is deterministic.
"""


def rank(candidates):
    """[(match_rank, doc)] → [doc] best first."""
    return [doc for _, doc in sorted(candidates, key=lambda c: (c[0], -(c[1].get("popularity") or 0), c[1]["_id"]))]
