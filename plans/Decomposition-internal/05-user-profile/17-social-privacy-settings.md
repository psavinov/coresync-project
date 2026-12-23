# I-05.17 · Social & privacy settings with live card preview

| Field | Value |
|-------|-------|
| **ID** | I-05.17 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 1.5 d |
| **Depends on** | I-05.16, I-05.14, I-05.15 |
| **Source** | [`05-user-profile.md`](../../05-user-profile.md) §5.3, §5.6 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Discoverable switch (requires consent + 18+), intents, life stage, languages, city, per-field `show{}`
- [x] 2. Live "this is how others see you" card using the anonymous serializer
- [x] 3. Completeness hint only inside this tab
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done:** `components/profile/SocialPrivacySettings.js` in Settings › Social & privacy: matching consent switch (consent kind `matching_values`), discoverable switch (disabled until consent and eligibility; missing reasons listed from `GET /social/eligibility`), intents, life stage, chat languages (12, named with `Intl.DisplayNames`), city (CitySetting), per-field `show{}` switches, `invites_from`. Changes autosave after 500 ms (no Save button on this tab). Live card: new `POST /users/<id>/profile/preview` runs `anonymous_card` on the profile with the unsaved draft (nothing stored) plus the k-anonymity rule (`anonymous_card(..., city_counts)` now applies `card_location`), and returns a sample alias, value titles in the account language and the city name; the SPA renders exactly that card. Completeness hint (intents, languages, life stage, city, bio) only in this tab. Tests: `backend/test/test_profile_preview.py` (preview equals the serializer output, no identity, draft not stored, city rule), `socialPrivacySettings.test.js`. Analytics consent (PrivacySettings) stays below on the same tab.

## Value

Users control exactly what others can see and preview their anonymous card before going public.

## Acceptance criteria

- [x] Preview matches the server's anonymous projection

