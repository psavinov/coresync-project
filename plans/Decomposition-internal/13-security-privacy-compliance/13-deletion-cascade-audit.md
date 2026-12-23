# I-13.13 · Deletion cascade completeness test

| Field | Value |
|-------|-------|
| **ID** | I-13.13 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-05.09 |
| **Source** | [`13-security-privacy-compliance.md`](../../13-security-privacy-compliance.md) §13.2 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Test that creates data in every collection, deletes the user, scans all collections for the id
- [x] 2. Fails when a new collection isn't covered
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `backend/test/test_deletion_completeness.py` (default suite): (1) every collection found by a static scan of backend/src (`db.<name>.`, `db["<name>"]`, `NAME = "<name>"` constants used as `db[NAME]`, index specs in db/ and migrations/) plus the collections the migrations create must be in `OWNED_BY_USER_ID` / `OWNED_BY_ID` / `users`, or in the test's `NOT_USER_DATA` map with a reason — verified to fail on a new unclassified collection; (2) a document for u1 and u2 in every owned collection (unique-index fields filled from `index_information`), `DELETE /users/u1`, then no document anywhere contains "u1" and u2's data is untouched. `match_candidates` is listed as not built yet (plan 06) — classify it when the social collections land.

## Value

Proves account deletion removes the user from every collection, now and as new ones are added.

## Acceptance criteria

- [x] Test part of the default suite

