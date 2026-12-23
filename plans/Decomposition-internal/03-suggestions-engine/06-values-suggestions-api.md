# I-03.06 · Localized values catalogue API with search

| Field | Value |
|-------|-------|
| **ID** | I-03.06 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 0.75 d |
| **Depends on** | I-03.04 |
| **Source** | [`03-suggestions-engine.md`](../../03-suggestions-engine.md) §3.5 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `GET /suggestions/values?lang=&q=&category=` searching title/description/keywords in lang + EN fallback
- [x] 2. `GET /suggestions/values/{key}?lang=`
- [x] 3. ETag + `Cache-Control: max-age=3600`; in-process LRU invalidated by catalogue version
- [x] 4. Tests: fallback, search per language, caching headers
- [x] 5. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. Public `GET /suggestions/values?lang=&q=&category=` and `GET /suggestions/values/<key>?lang=` (also under `/api/v1/…`, which the `/default_values` deprecation `Link` names). Language: `lang` → `Accept-Language` → en; texts fall back to EN per field and `lang` in each item says which was used. Search (casefolded) in the requested language and EN: title prefix > title > keyword prefix > description, then popularity, then title. Unknown category → 400.
- `suggestions/repository.py`: in-process cache per (database, collection), invalidated by catalogue version (count + newest `updated_at`); only active templates. Responses: `ETag`, `Cache-Control: public, max-age=3600`, `Vary: Accept-Language`; `If-None-Match` → 304.
- Response shape: `{lang, items: [{key, category, title, description, keywords, suggested_color, lang}]}`.
- Tests: `backend/test/test_suggestions_api.py`.

## Value

Users can search the value catalogue in their own language ("семья", "familia").

## Acceptance criteria

- [x] Search for a Russian keyword returns the matching template

