# I-05.20 · Derived profile signals job

| Field | Value |
|-------|-------|
| **ID** | I-05.20 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-05.01, I-12.08 |
| **Source** | [`05-user-profile.md`](../../05-user-profile.md) §5.4 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Job recomputing `derived.*` on value/goal/check-in changes (debounced) and nightly
- [x] 2. Never user-editable; tests
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done:** `backend/src/util/derived_signals.py`: `compute` (top_values = template keys of the 5 highest-weight active values; focus_areas = their catalogue categories by summed weight; age_bracket from date_of_birth on the user's local day; streak_days = consecutive local days with a "done" check-in ending today or yesterday; goals_achieved = active achieved goals), `recompute`, `mark_dirty` (sets `profiles.derived_due_at = now + 30 s` only if unset, so a burst = one run). One `after_request` hook marks the profile after any successful write under `/users/<id>/values|goals|actions/<id>/logs|onboarding` and `PATCH /users/<id>` (date of birth). Jobs `backend/src/jobs/derived.py`: `recompute_due_profiles` every minute, `recompute_all_profiles` nightly 03:10 (birthdays, broken streaks). Migration **0042_derived_signals** (sparse `derived_due_at` index). `derived` stays rejected by `PATCH /profile` (serializer DERIVED_FIELDS read-only). Tests `backend/test/test_derived_signals.py`. Latency: ≤ 30 s debounce + ≤ 1 min scheduler tick.

## Value

Matching and badges get top values, focus areas, age bracket and streaks automatically, with no extra typing.

## Acceptance criteria

- [x] Derived fields update within the debounce window after a change

