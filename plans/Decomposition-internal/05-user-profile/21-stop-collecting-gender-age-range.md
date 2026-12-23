# I-05.21 · Stop collecting `age_range` and `gender`

| Field | Value |
|-------|-------|
| **ID** | I-05.21 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.25 d |
| **Depends on** | I-05.16 |
| **Source** | [`05-user-profile.md`](../../05-user-profile.md) §5.3, §5.7 step 3 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Remove fields from Settings and sign-up
- [x] 2. Migration plan for existing values documented (purge after notice)
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done:** Settings no longer shows gender or age range (sign-up never did); `EDITABLE_FIELDS` dropped them; `ageRangeFor` and the i18n keys removed. API: `RETIRED_FIELDS` ignored in sign-up and `PATCH /users/<id>`, not returned in user JSON, age range no longer derived (B-008 back-fill migration 0027 and `util.age.age_range_for` kept for history). Purge: `backend/src/util/retired_fields.py` + `backend/scripts/purge_retired_fields.py` (dry run by default, `--confirm`, `--field location` for I-05.19); plan in `docs/privacy/retired-fields.md` (notice ≥ 30 days, then purge, then drop the model fields). **Owner action, not blocking:** choose the purge date and publish the notice. Tests: backend `test_age_range.py` rewritten (+ purge), frontend `ageRange.test.js` now asserts no UI collects or sends them.

## Value

Data minimisation: fields that aren't used are no longer asked for.

## Acceptance criteria

- [x] No UI collects these fields

