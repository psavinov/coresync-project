# I-03.02 · Pydantic models for value/goal/action templates

| Field | Value |
|-------|-------|
| **ID** | I-03.02 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | — |
| **Source** | [`03-suggestions-engine.md`](../../03-suggestions-engine.md) §3.3 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Models per §3.3 with i18n maps, lengths (value title ≤ 30, goal ≤ 60, targets/summary ≤ 120), slug regex
- [x] 2. Cross-reference validation (goal → values, action → goals)
- [x] 3. Unit tests
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `backend/src/suggestions/models.py`: `ValueTemplate`, `GoalTemplate`, `ActionTemplate` (extra fields forbidden, whitespace stripped), i18n maps keyed `en|ru|es` with `en` mandatory; limits value title ≤ 30 / description ≤ 200 / ≤ 12 keywords, goal title ≤ 60, targets ≤ 120, summary ≤ 120; ids `slug`, `value.goal`, `value.goal.action`; categories = the 8 of I-09.12; `repeat_rule` reuses `RepeatRule` (aliases like `biweekly` normalised).
- `validate_catalogue(raw, required_languages=LANGUAGES)` → `(Catalogue | None, errors)`: per-template errors with id and field, duplicate ids, missing languages (pass `("en",)` for drafts), unresolved goal → value and action → goal references, duplicate value titles per language.
- Added `PyYAML==6.0.3` to `requirements.txt` for the content files (I-03.01/03).
- Tests: `backend/test/test_suggestion_models.py`.

## Value

Guarantees every catalogue entry fits the UI (length limits) and exists in all three languages.

## Acceptance criteria

- [x] Invalid fixtures produce clear errors

