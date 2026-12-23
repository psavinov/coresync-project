# I-07.07 · Apply gating to existing features

| Field | Value |
|-------|-------|
| **ID** | I-07.07 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-07.06 |
| **Source** | [`07-rbac.md`](../../07-rbac.md) §7.11 phase 2 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `values.max` on value create (existing values stay editable)
- [x] 2. `actions.google_calendar` check
- [x] 3. Tests
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done:** `values.max` checked in `create_value` and `restore_value_route` (`check_limit(usage=active_value_count)`: active values only, so archive frees a slot and restore needs one); PATCH/archive/delete never gated. `actions.google_calendar` via `require_enabled` in `_prepare_action` when `google: true` (single + batch create). Tests: `backend/test/test_rbac_gating.py` (11th value → LIMIT_REACHED, downgrade keeps values editable, restore, advanced tier, calendar off → FEATURE_NOT_AVAILABLE). Docs: `docs/security/rbac.md` "What is gated today". Frontend hiding of the calendar option comes with I-07.12's `useEntitlement`.

## Value

Tier rules apply today: value limit per plan and Google Calendar export as an entitlement.

## Acceptance criteria

- [x] Free user creating an 11th value gets `LIMIT_REACHED`

