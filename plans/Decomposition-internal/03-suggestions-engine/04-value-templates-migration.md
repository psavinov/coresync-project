# I-03.04 · `value_templates` collection + deprecated `/default_values` alias

| Field | Value |
|-------|-------|
| **ID** | I-03.04 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-03.03, I-03.01 |
| **Source** | [`03-suggestions-engine.md`](../../03-suggestions-engine.md) §3.7 steps 2 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Migration creating `value_templates` from the YAML import
- [x] 2. Keep `GET /default_values` returning EN `{_id,title,description}` from templates (deprecation header)
- [x] 3. Seed instructions in the local setup docs
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. Migration `0011_suggestion_templates`: `SUGGESTION_INDEXES` (value_templates active+category, goal_templates value_keys+active, action_templates goal_template_ids+active) and a draft (EN) seed via `run_import`; idempotent; `SUGGESTIONS_SEED=0` skips the seed (set in `test/conftest.py`). `down` drops indexes only.
- `GET /default_values` serves active `value_templates` as EN `{_id, title, description, keywords}` sorted by id, with `Deprecation: true` and `Link: </api/v1/suggestions/values>; rel="successor-version"`; falls back to the legacy `default_values` collection when templates are absent. `returns_json` accepts an optional headers item.
- Safety: the importer refuses an empty content tree (would deactivate everything). Content dir: `SUGGESTIONS_CONTENT_DIR`; compose `migrate` mounts `./content`. Seed docs: `backend/src/migrations/README.md`.
- Value ids are now slugs (`family`) instead of the old UUIDs; the FE only matches default values by title, so nothing breaks (I-03.05 backfills `template_key`). Next migration number: **0012**.
- Tests: `backend/test/test_suggestion_import.py` (migration + alias).

## Value

Replaces the English-only catalogue with the localized one, without breaking current clients.

## Acceptance criteria

- [x] Old FE still works against the alias (same `{_id, title, description}` shape, plus `keywords`)

