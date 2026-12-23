# I-05.01 · `profiles` collection and model (split from `users`)

| Field | Value |
|-------|-------|
| **ID** | I-05.01 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | — |
| **Source** | [`05-user-profile.md`](../../05-user-profile.md) §5.3–5.4 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Pydantic `Profile` per §5.4 (identity, matching signals, social prefs, notify, derived)
- [x] 2. Unique case-insensitive `handle_lc` index
- [x] 3. Unit tests
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done: `backend/src/db/model/profile.py` — `Profile` (`extra="forbid"`, so auth fields like password/token_version/email can't exist) with `ShowFlags`, `ConsentState`, `SocialPrefs` (discoverable requires matching consent), `NotifyPrefs`, `Derived`; enums `INTENTS`, `LIFE_STAGES`, `INVITES_FROM`, `EMAIL_DIGEST`, `AGE_BRACKETS`; handle 1–20 `[A-Za-z0-9_-]`, reserved words blocked, `handle_lc` always recomputed; `handle_changed_at` for the 30-day rule (I-05.04).
- Helpers: `age_bracket(dob)`, `slugify()`, `provisional_handle(name)` (`ada-lovelace-4821`, callers retry on DuplicateKeyError) for I-05.03.
- Migration `0008_profiles_indexes`: unique `profiles.handle_lc`. No profile documents are written yet (migration I-05.03, API I-05.04).

## Value

Separates personal/social data from auth secrets, so password hashes and token versions can never leak through profile endpoints.

## Acceptance criteria

- [x] Model rejects invalid enums and over-length fields (`backend/test/test_profile_model.py`)

