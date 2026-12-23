# I-03.01 · Curate the value catalogue (~120 values) into YAML

| Field | Value |
|-------|-------|
| **ID** | I-03.01 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | — |
| **Source** | [`03-suggestions-engine.md`](../../03-suggestions-engine.md) §3.1, §3.4, §3.7 step 1 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Convert `docs/values_examples.json` (JS module) into real JSON
- [x] 2. Merge with `default_values.json`, drop non-life values ("profitability", "neat", …), assign a category
- [x] 3. Write `content/suggestions/<category>/<value>.yaml` with EN title/description/keywords and existing RU
- [x] 4. Mark missing ES/RU fields for translation
- [x] 5. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. 120 values in `content/suggestions/<category>/<slug>.yaml` (relationships 18, health 12, growth 34, career 16, finance 5, community 16, spirit 8, fun 11), EN title/description/keywords (49 descriptions reused from `default_values.json`, the rest written to the glossary tone), category colour as `suggested_color`. Format and curation rules: `content/suggestions/README.md`.
- Translations: 89 values carry a RU draft title from `docs/values_examples.json` (only where the source id is the same concept; "appreciation" was mistranslated and dropped) under `translations_pending.ru`; all ES and 31 RU are `status: missing` — for I-03.16.
- `docs/values_examples.json` is now real JSON. Loader: `backend/src/suggestions/content.py` (`load_tree()`; actions nested under goals get their goal id). Tests: `backend/test/test_suggestion_content.py`.
- Finance is thin (5 values: wealth, security, stability, financial freedom, prosperity); revisit with the content waves.

## Value

Produces one clean, reviewable list of life values (merging the two inconsistent lists) that every later suggestion builds on.

## Acceptance criteria

- [x] ~120 values, each with a stable slug and category
- [x] No duplicates (case/language-insensitive)

