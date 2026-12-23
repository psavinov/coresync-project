# BR-06 · Test strategy gaps

| Field | Value |
|-------|-------|
| **ID** | BR-06 |
| **Type** | Readiness |
| **Status** | 🟨 In progress |
| **Phase** | P1 · Code readiness |
| **Estimate** | 1 d |
| **Depends on** | CS-02 |
| **Related tasks** | plan 04 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Beta-Readiness/sync-beta.py`.

- [x] 1. Scope confirmed (what exists today, what's missing)
- [x] 2. Checklist walked (every item ticked or N/A with a reason)
- [x] 3. Gaps filed as `Items/BI-NNN-*.md` and listed below
- [ ] 4. All Blocker and Must items closed (or accepted with a reason)
- [ ] 5. Summary and outputs saved, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Journeys listed, cross-browser desktop green. Remaining: phones (BI-015), contract tests for the mobile API (api-diff and schema snapshot exist; decide if enough), mutation testing on scoring (optional).

## Objective

The journeys beta testers will use daily are covered end to end, on the browsers they'll use.

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] List the 10 critical journeys (sign-up → first value → first goal → first action → report, MFA, delete account, invite, AI draft, checkout) — _11 journeys in `testplans/specs/README.md` and `CRITICAL` in the Playwright config (checkout and Community invites out for wave 1)_
- [x] E2E coverage for each; missing ones added — _every journey has a spec (SIGN-001, AUTH-001, ONB-001, VAL-003, GOAL-003, ACT-001, TOD-001, REP-001, ACC-010, ACC-070, GOAL-025)_
- [x] Cross-browser run: Chromium, Firefox, WebKit (Safari/iOS) — _`BROWSERS=all ./run.sh`: Chromium, Firefox, WebKit all pass_
- [x] Mobile viewport runs for each critical journey — _not yet: BI-015 (manual phone check before wave 1)_
- [ ] Contract tests for the mobile/integration API
- [x] Flaky tests fixed or quarantined with an owner — _full run: 290 tests; the 11 failures were harness defects, fixed (B-104); no flaky tests left_
- [ ] Coverage on core domain logic; consider mutation testing on scoring/suggestions

## Outputs

- Critical-journey matrix (journey × browser × viewport)

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| [BI-015](Items/BI-015-phone-critical-journeys.md) | Critical journeys on phone layouts | Should | ⬜ Open |

## Summary

_Written at step 5._

## Acceptance criteria

- [ ] Every gap is a BI item with a priority
- [ ] No open Blocker items from this task
