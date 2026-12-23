# B-040 · City search says "No matching city" for every query ("Madri") when GeoNames was never imported

| Field | Value |
|-------|-------|
| **ID** | B-040 |
| **Type** | Bug |
| **Status** | ✅ Fixed |
| **Severity** | S2 Major |
| **Area** | Backend · places (`places/controller.py`); Ops · GeoNames import (`Makefile`, `docs/local-development.md`) |
| **Found in** | Settings › Profile › City picker, local compose stack |
| **Related tasks** | I-05.15, I-05.19 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Done. Local stack imported with `make places` (34 274 cities); "Madri" → Madrid, ES first. Rebuild the api image
  (`docker compose up -d --build api`) to get the 503 answer in the running stack.

## Description

Typing a city name ("Madri") in the profile's city picker always shows "No matching city", so no city can be chosen.

## Steps to reproduce

1. Start the compose stack on a fresh database.
2. Settings › Profile › City, type "Madri".

## Expected

Madrid, ES (and other matches) in the list.

## Actual

"No matching city" for every query. `GET /api/v1/places?q=Madri` answers `200 {"items": []}`.

## Analysis

The `places` collection is empty (`count_documents({}) == 0`): GeoNames data is only loaded by a manual
`import_places.py` run (docs/local-development.md, "Known gaps"), which nobody did on this stack. The search code itself
is correct (prefix regex on normalised `search`; "madri" matches Madrid once data is there).

Two defects make this look like a search bug instead of a setup gap:

1. With no data, `GET /places` answers an empty list, which the picker shows as "No matching city": nothing tells the
   user (or the operator) that the city directory is missing.
2. The import takes a manual download plus a long command; there is no one-step way to load it.

Fix: `GET /places` answers `503 PLACES_NOT_IMPORTED` (and logs a warning) when the collection is empty, so the picker
shows "City search isn't available right now."; add `make places` that downloads `cities15000.zip` into `build/geonames/`
and imports it into the running compose stack; update the docs.

## Acceptance criteria

- [x] With no places imported, the search answers 503 `PLACES_NOT_IMPORTED`, not an empty list.
- [x] `make places` loads the cities into the local stack; "Madri" then returns Madrid, ES first.
- [x] Regression test for the empty-collection answer (`backend/test/test_places.py`).
