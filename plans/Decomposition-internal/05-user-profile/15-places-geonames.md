# I-05.15 · City autocomplete from a local GeoNames import

| Field | Value |
|-------|-------|
| **ID** | I-05.15 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | — |
| **Source** | [`05-user-profile.md`](../../05-user-profile.md) §5.5 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `scripts/import_places.py` loading `cities15000` + alternate names (en/ru/es) into `places` with a text index
- [x] 2. `GET /places?q=&country=&lang=` (rate-limited)
- [x] 3. Tests with a small fixture dump
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done:** `backend/src/places/` (`normalise`: casefold, Latin accents stripped, ё→е; `importer.py`: reads `cities15000` .zip/.txt (feature class P only) + optional `alternateNamesV2` for en/ru/es display names (preferred > short > first; colloquial/historic skipped), upserts with an `import_id` then deletes stale rows; `controller.py`: `GET /places?q=&country=&lang=` (signed in, 60/min, ≥ 2 chars, regex escaped, ≤ 10 by population) and `GET /places/<id>`). Thin CLI `backend/scripts/import_places.py` (no network; files downloaded by hand). **Deviation:** prefix search on an indexed `search` array of normalised names instead of a text index (text search matches whole words, so "Мад" wouldn't find "Мадрид"). Migration **0041_places**; `places` classified as non-user data. Profile PATCH: `city_id` must exist in `places` and sets `country`. SPA helper `util/api/places.api.js` (the picker UI comes with the Social settings tab). Tests `backend/test/test_places.py` with fixture dumps in `backend/test/fixtures/geonames/` (incl. a no-network check). Not done: the real dump isn't imported anywhere yet (owner downloads it; command in docs/local-development.md). CC BY 4.0: the picker must credit "GeoNames" where it shows results.

## Value

Location becomes a structured city (good for matching) with no geolocation and no external API.

## Acceptance criteria

- [x] Search "Мадрид" returns Madrid
- [x] No external calls at runtime

