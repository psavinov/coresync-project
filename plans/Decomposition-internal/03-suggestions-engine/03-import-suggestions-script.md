# I-03.03 · `scripts/import_suggestions.py`: validated, idempotent import

| Field | Value |
|-------|-------|
| **ID** | I-03.03 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-03.02, I-12.06 |
| **Source** | [`03-suggestions-engine.md`](../../03-suggestions-engine.md) §3.4 step 4 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Load YAML tree, validate with models, upsert by id, bump `version`, deactivate removed ids (never delete)
- [x] 2. `--dry-run` mode with a diff summary
- [x] 3. Tests: idempotency (run twice → no diff), deactivation, reference errors
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `backend/src/suggestions/importer.py` (`python -m suggestions.importer` or `backend/scripts/import_suggestions.py`; flags `--dry-run`, `--draft`, `--content`): validate everything first (no writes on any error), then upsert into `value_templates` / `goal_templates` / `action_templates` by `_id`; changed content → `version + 1`, `updated_at`; removed ids → `active: false` (never deleted), reactivated when they return; `popularity` starts at 0 and is never overwritten. Prints a per-collection summary (created / updated / deactivated / unchanged).
- Publishing requires en+ru+es, so today only `--draft` passes (RU/ES pending, I-03.16). Collections and indexes come with I-03.04's migration.
- Tests: `backend/test/test_suggestion_import.py` (idempotency, version bump, popularity kept, deactivation/reactivation, reference errors, dry run, CLI, the repo content as a draft).

## Value

Content editors can change YAML and safely publish it: invalid content never reaches the database, and user links never break.

## Acceptance criteria

- [x] Second run reports 0 changes

