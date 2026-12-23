# I-15.14 · CSV/JSON import of goals and habits (later)

| Field | Value |
|-------|-------|
| **ID** | I-15.14 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 2 d |
| **Depends on** | I-15.01 |
| **Source** | [`15-api-mobile-integrations.md`](../../15-api-mobile-integrations.md) §15.3 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Import endpoint + templates for common formats
- [x] 2. Preview and confirm UI
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. Backend `backend/src/data_import/`: parser (auto-detects `coresync_csv`, `coresync_json`, `habits_csv`, Loop Habit Tracker `loop_csv`; CSV dialect sniffing, BOM; 1 MB / 500 rows), service (`plan`: per-row validation with `{field, code}` errors, case-insensitive reuse of existing values/goals, skips existing actions, `values.max` per row; `commit`: re-plans on current data and inserts through the Value/Goal/Action models), controller `POST /users/<id>/import/preview`, `POST /users/<id>/import` (@idempotent, 201), public `GET /import/templates/<name>` (coresync.csv/json, habits.csv). Analytics event `data_imported` (events.json + frontend copy).
- Frontend: `components/ImportData.js` in Settings › Security (file picker, template links, preview table with status badges and localized row errors, confirm/cancel), `util/api/import.api.js` (typed apiCall). Strings en/ru/es (`settings.import.*`).
- Tests: `test_data_import.py` (16, both path modes), `ImportData.test.js` (4, incl. axe). Docs `docs/api/import.md`, CHANGELOG. `schema.d.ts` regenerated.

## Value

Lowers switching cost from other apps.

## Acceptance criteria

- [x] Invalid rows reported, valid rows imported

