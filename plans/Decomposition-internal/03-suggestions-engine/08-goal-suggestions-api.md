# I-03.08 · Goal suggestions API for a user's value

| Field | Value |
|-------|-------|
| **ID** | I-03.08 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-03.05 |
| **Source** | [`03-suggestions-engine.md`](../../03-suggestions-engine.md) §3.5 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `GET /users/{id}/suggestions/goals?value_id=&lang=&limit=10`
- [x] 2. Use `template_key`, or keyword-overlap mapping for custom values (any language)
- [x] 3. Exclude goals the user already has (`template_id` or fuzzy title)
- [x] 4. Tests
- [x] 5. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done: `GET /users/{id}/suggestions/goals?value_id=&lang=&limit=10` (also under `/api/v1`) in `suggestions/controller.py`; logic in `suggestions/personal.py`, ordering in `suggestions/ranking.py` (match rank → popularity → id; I-03.10 extends it). Linked values use `template_key`; custom values map to ≤ 3 value templates by word overlap across all languages (title ×4, keywords ×3, description ×1, any of its goal titles +2) with a light EN suffix stemmer + 4-letter prefix match. Leaves out goals with the same `template_id` or a title with difflib ratio ≥ 0.85 (archived goals don't count). Response: `{lang, value_id, value_keys, matched_by: template|keywords, items: [{id, value_keys, title, min, mid, max, horizon, default_weight, tags, lang}]}`. Tests: `test_suggestions_personal.py`. The real catalogue has no goals yet (I-03.15), so the endpoint returns `[]` until content lands; EN `health` keywords lack "sport"/"exercise" (RU/ES have them) — add with I-03.15.

## Value

Users with an empty value get 10 relevant, ready-made goal ideas instead of a blank screen.

## Acceptance criteria

- [x] Custom value "Running" maps to Health-related templates

