# I-03.05 · `values.template_key` + backfill

| Field | Value |
|-------|-------|
| **ID** | I-03.05 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-03.04 |
| **Source** | [`03-suggestions-engine.md`](../../03-suggestions-engine.md) §3.2, §3.7 step 3 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Add optional `template_key` to Value model and create/update endpoints (validated active)
- [x] 2. Migration: case-insensitive match against all language titles; unmatched stay custom
- [x] 3. Add `template_id` to goals and actions models similarly
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `TemplateKey` type (`db/model/types.py`); `Value.template_key` (also in `ValueUpdate`, null unlinks), `Goal.template_id`, `Action.template_id`. Create (and value PATCH) reject unknown or inactive templates with 400 `UNKNOWN_TEMPLATE` (`suggestions/links.py`; EN message added, error-code doc updated).
- Migration `0012_value_template_keys`: case-insensitive, whitespace-normalised match against every language title of `value_templates`; matched → `template_key` + `custom: false`; unmatched untouched; only values without a key; logs and returns `{matched, unmatched}`. `down` unsets the field. Next migration: **0013**.
- Tests in `backend/test/test_suggestion_import.py`. FE sending `template_key` is I-03.07.

## Value

Links user values to catalogue entries by key, so descriptions, suggestions and matching work in any language and after renames.

## Acceptance criteria

- [x] Backfill is idempotent and logs match counts

