# I-05.03 · Migrate users → profiles

| Field | Value |
|-------|-------|
| **ID** | I-05.03 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-05.01, I-12.06 |
| **Source** | [`05-user-profile.md`](../../05-user-profile.md) §5.7 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `display_name = name`; derive `age_bracket`; parse `location` into country/city when confident
- [x] 2. Generate unique provisional handles (`ada-lovelace-4821`)
- [x] 3. All social defaults off; batch + idempotent; fixture test
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `backend/src/util/profiles.py`: `ensure_profile(db, user)` (private defaults, provisional handle with up to 20 retries on duplicate, `derived.age_bracket` from DOB, `country` only when the location ends with an exact country name (EN/ES/RU table) or ISO code; city left empty for the Social setup / GeoNames picker I-05.15). Sign-up (`POST /users`) now creates the profile too.
- Migration `0018_users_to_profiles` (batches of 500 by `_id`, skips existing profiles): also records consents with source `migration` — terms + privacy version `legacy` (so re-consent asks for the current ones) when `agreed_with_terms`, marketing = `subscribed_to_news`; kinds already recorded are skipped. `down` removes only migration consents (profiles stay). Next migration number **0019**.
- `age_range` / `gender` are untouched (plans/05 §5.7 step 3 needs a privacy-policy decision).
- Tests: `backend/test/test_profiles_migration.py`.

## Value

Every existing user gets a profile with sensible private defaults and a provisional handle.

## Acceptance criteria

- [x] Re-running the migration changes nothing

