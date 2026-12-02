"""Ordering of goal and action suggestions (I-03.10, plans/03 §3.5 "Ranking v1").

Templates the user already has never get here (personal.py leaves them out). The rest are ordered by:
1. not dismissed by this user before dismissed ones;
2. the match: requested level / horizon first, then how the template was reached (linked value before mapped
   ones, the goal's own template before its value's) — callers pass it as a tuple;
3. popularity: the Bayesian-smoothed acceptance rate (suggestions/events.py), higher first;
4. editorial order (position in the content tree), then the id, so the order is deterministic.
"""


def rank(candidates, dismissed=frozenset()):
    """[(match_key, doc)] → [doc] best first."""
    def key(candidate):
        match, doc = candidate
        return (doc["_id"] in dismissed, match, -(doc.get("popularity") or 0), doc.get("order", 1 << 30), doc["_id"])
    return [doc for _, doc in sorted(candidates, key=key)]
