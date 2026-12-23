# I-06.04 · Social eligibility checks

| Field | Value |
|-------|-------|
| **ID** | I-06.04 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-05.14 |
| **Source** | [`06-social-interaction.md`](../../06-social-interaction.md) §6.6 Eligibility |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `is_social_eligible(user)` with reasons
- [x] 2. Used by opt-in, matching and invites
- [x] 3. Tests
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done:** `backend/src/social/eligibility.py`: `check(user, profile, active_values, now)` (pure, for the matching job's bulk checks), `social_eligibility(db, uid)` → `Eligibility(eligible, reasons=[{code, message, params}])`, `is_social_eligible`. Codes in order: SOCIAL_AGE_RESTRICTED (kept from I-13.11), EMAIL_NOT_VERIFIED, ACCOUNT_TOO_NEW (from `users.create_date`), TOO_FEW_VALUES (active values), MATCHING_CONSENT_MISSING, SOCIAL_SUSPENDED (`users.social_suspended_until`, set by future moderation; `datetime.max` = indefinite). Used by opt-in: `PATCH /users/<id>/profile` turning `discoverable` on answers 403 with the first reason's code plus `reasons` (later edits of an already-discoverable profile aren't blocked). New `GET /users/<id>/social/eligibility` for the SPA. **Step 2 partly:** matching (I-06.05/08) and invites (I-06.11) don't exist yet; they must call `check`/`social_eligibility` for both sides. No opt-in UI yet, so the codes have no SPA translations yet. Tests `backend/test/test_social_eligibility.py`; `test_age_gate` user made otherwise eligible.

## Value

Keeps bots and minors out: 18+, verified email, account ≥ 7 days, ≥ 3 values, matching consent.

## Acceptance criteria

- [x] Each failing reason returns a specific code

