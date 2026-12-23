# B-105 · Reverting migrations fails at 0020 and leaves `reports` without an index

| Field | Value |
|-------|-------|
| **ID** | B-105 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S2 Major |
| **Area** | Backend · migrations (`migrations/versions/*`, `db/indexes.py`) |
| **Found in** | BI-012 migration rehearsal (E2E stack, 150 users) |
| **Related tasks** | BI-012, BR-03, BR-12 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Found by the BI-012 rehearsal (revert all, upgrade again).
- Fixed: `db.indexes.drop_index` ignores a missing index or collection; all 45 `drop_index` calls in `down()`s use it. 0015 refuses with a clear message while the inbox holds messages. Tests `test_every_real_migration_reverts_and_reapplies_to_the_same_indexes`, `test_reverting_0015_while_the_inbox_exists_refuses_without_changes`. Rehearsal on real Mongo: revert all 60 and upgrade, twice, identical counts and indexes.

## Description

`0020_reports_indexes` builds from the shared `REPORT_INDEXES`, which later gained `uniq_user_week` (owned by
`0022`). Reverting `0022` drops it, then `0020.down` drops `user_created_desc` and fails on the already-dropped
`uniq_user_week` (IndexNotFound). `0020` stays marked applied, so the next upgrade doesn't recreate
`user_created_desc`: report history reads lose their index. Same risk in every `down()` that drops by name.

## Steps to reproduce

1. Database at head with data. 2. Revert migrations newest first down to `0020`.

## Expected

Every `down()` completes; upgrading again restores the same indexes.

## Actual

`OperationFailure: index not found with name [uniq_user_week]`; after upgrading, `reports` has 2 indexes instead of 3.

## Fix

Idempotent index drops in all `down()`s (`db.indexes.drop_index`); `0015.down` refuses with an explanation when
`notifications` is the live inbox (an empty one is dropped first).
