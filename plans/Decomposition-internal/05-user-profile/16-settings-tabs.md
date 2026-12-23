# I-05.16 · Settings restructured into tabs

| Field | Value |
|-------|-------|
| **ID** | I-05.16 |
| **Type** | UX |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-04.01 |
| **Source** | [`05-user-profile.md`](../../05-user-profile.md) §5.6 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Routes `/settings/profile|social|account|language|appearance`
- [x] 2. Move existing fields into the right tabs
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done:** `components/Settings.js`: tabs Profile (name, date of birth) · Social & privacy (gender, location, age range, PrivacySettings) · Account (email + pending change, news, AccountSecurity, StaffLinks) · Language (radio list, saved to the account via useLanguageSync) · Appearance (Light/Dark/System via useTheme). `SETTINGS_TABS`, `resolveSettingsTab` (old names: general→profile, privacy→social, security→account; unknown→profile). `routes/CanvasRoute.js` passes the tab from `/settings/<tab>` and rewrites `/settings` and old/unknown names with a replace-redirect; switching tabs replaces the URL. Rendered without a router (Header fallback, tests) it keeps local state. Save shows only on tabs with saved fields. Still a dialog over the canvas (not a full page). Tests: `settingsTabs.test.js` + existing Settings tests moved to the new tabs. Follow-ups: the Social tab still has the free-text location with "Locate me" (browser geolocation + Nominatim); replace it with the I-05.15 city picker (`util/api/places.api.js`, credit GeoNames) in the profile-fields task.

## Value

Settings become easy to scan: Profile · Social & privacy · Account · Language · Appearance.

## Acceptance criteria

- [x] Deep links to each tab work

