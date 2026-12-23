# I-05.19 · Replace "Locate me" with city autocomplete

| Field | Value |
|-------|-------|
| **ID** | I-05.19 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-05.15 |
| **Source** | [`05-user-profile.md`](../../05-user-profile.md) §5.6 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Remove reverse-geocoding code and coordinates
- [x] 2. City combobox using `/places`
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done:** "Locate me", reverse geocoding (Nominatim) and the free-text location are gone from Settings. New `components/profile/CityPicker.js` (ARIA 1.2 combobox over `GET /places`, 250 ms debounce, ≥ 2 chars, arrow/Enter/Escape, late answers dropped, "City data: GeoNames (CC BY 4.0)" credit in the list) and `CitySetting.js` (loads/saves `profiles.city_id` at once via new `util/api/profile.api.js`; the server sets the country). CSP drops nominatim.openstreetmap.org; Permissions-Policy is now `geolocation=()`. API: `users.location` added to `RETIRED_FIELDS` (ignored on sign-up/update, not returned); purge via `purge_retired_fields.py --field location` per `docs/privacy/retired-fields.md`. Tests: `cityPicker.test.js` (incl. a source scan that fails on any `navigator.geolocation`/nominatim), old geolocation tests removed.

## Value

Removes precise geolocation; users pick their city instead (privacy by design).

## Acceptance criteria

- [x] No `navigator.geolocation` calls remain

