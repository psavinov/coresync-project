# I-03.07 · Frontend: link values by `template_key` (not English title)

| Field | Value |
|-------|-------|
| **ID** | I-03.07 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.25 d |
| **Depends on** | I-03.05 |
| **Source** | [`03-suggestions-engine.md`](../../03-suggestions-engine.md) §3.7 step 4 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Replace title matching in `MyCoreSync` with `template_key`
- [x] 2. Send `template_key` when creating from the catalogue
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `catalogueEntryFor(value, catalogue)` (exported from `canvas/MyCoreSync.js`): by `template_key`; legacy values without a key fall back to the title; custom → none. ValueEditor sends `template_key` when the picked catalogue entry carries one; "Add your own" never does.
- `/default_values` items from templates now include `template_key` (legacy collection items don't, so a not-yet-migrated DB never gets an invalid key).
- The editor still reads the EN alias; the localized catalogue (`/suggestions/values?lang=`) arrives with the grid (I-03.11).
- Tests: `src/__tests__/canvas/templateKey.test.js`, backend alias assertion.

## Value

Catalogue descriptions keep working after a user renames a value or switches language.

## Acceptance criteria

- [x] Renamed values still show their catalogue description

