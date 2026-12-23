# I-03.11 · Value editor: catalogue grid with categories and search

| Field | Value |
|-------|-------|
| **ID** | I-03.11 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 1.5 d |
| **Depends on** | I-03.06, I-01.03 |
| **Source** | [`03-suggestions-engine.md`](../../03-suggestions-engine.md) §3.6 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Chips grouped by category, localized search, description on hover/tap, selected values marked
- [x] 2. "Add your own" stays
- [x] 3. Keyboard and screen-reader accessible (APG pattern)
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Input from I-09.12: category headers/chips use `<Icon name={categoryIcon(category)} />` from `src/icons/categories.js` (8 categories + `category-other` fallback). Using it here closes I-09.12's acceptance.

## Value

Choosing values becomes browsing a friendly, localized catalogue instead of guessing names in a typeahead.

## Acceptance criteria

- [x] Adding from the grid stores `template_key`

