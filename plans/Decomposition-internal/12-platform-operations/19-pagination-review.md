# I-12.19 · Query and index review for list endpoints

| Field | Value |
|-------|-------|
| **ID** | I-12.19 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-15.04 |
| **Source** | [`12-platform-operations.md`](../../12-platform-operations.md) §12.8 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `explain()` every list query; add missing indexes via migration
- [x] 2. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done: every GET-request read in the test suite captured (`CAPTURE_QUERIES`, test/conftest.py) and explained against real MongoDB with the migrations' indexes (`backend/scripts/explain_queries.py`): 221 shapes, 18 scans on user-sized collections → migration 0050 (10 indexes) → 0. Remaining scans are config/catalogue-sized collections (allow-listed in the script). Results: docs/performance-baseline.md.

## Value

List screens stay fast when users have hundreds of items.

## Acceptance criteria

- [x] No collection scans on list endpoints

