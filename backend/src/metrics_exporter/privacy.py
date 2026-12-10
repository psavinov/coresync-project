"""k-anonymity floor for every business gauge the exporter serves (docs/privacy/business-metrics.md §5).

1. Ratios, means, percentiles: removed (not set to 0) when fewer than K_MIN users contribute (`enough`).
2. Breakdowns: a bucket with 1 … K_MIN − 1 users is removed (`suppress`). When exactly one bucket of a group whose
   total is known (a partition: the buckets add up to an exposed total, or shares add up to 1) is removed, the
   smallest other bucket of that group is removed as well, so the hidden one can't be recovered by subtraction.
   "Smallest" prefers a bucket with users: removing an empty one would only say "the hidden user is in one of
   these two" and would hide a zero, which rule 3 shows. An empty bucket goes only when no other is left.
3. Zero is allowed: a bucket with no users says nothing about anyone.
4. Whole-population totals aren't passed through here (entity counts, DAU, sign-ups, backlogs).

K_MIN is the only constant; raising it needs no other change.
"""
K_MIN = 5


def enough(users):
    """Rule 1: may a ratio / mean / percentile computed over `users` contributors be shown?"""
    return users is not None and users >= K_MIN


def suppress(buckets, partitions=()):
    """{label: (value, users)} → {label: value} without the buckets rules 2 and 3 remove.

    `partitions` lists groups of labels whose sum is known; pass `[tuple(buckets)]` when the whole breakdown is one."""
    removed = {label for label, (_, users) in buckets.items() if 0 < users < K_MIN}
    for group in partitions:
        hidden = [label for label in group if label in removed]
        if len(hidden) == 1:
            others = [label for label in group if label in buckets and label not in removed]
            if others:
                removed.add(min(others, key=lambda label: (buckets[label][1] == 0, buckets[label][1],
                                                           buckets[label][0], label)))
    return {label: value for label, (value, _) in buckets.items() if label not in removed}
