# BR-21 · Real-world quality pass

| Field | Value |
|-------|-------|
| **ID** | BR-21 |
| **Type** | Readiness |
| **Status** | ⬜ Not started |
| **Phase** | P4 · Beta programme & product |
| **Estimate** | 1 d |
| **Depends on** | BR-06, BR-07 |
| **Related tasks** | plans 01, 04 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Beta-Readiness/sync-beta.py`.

- [ ] 1. Scope confirmed (what exists today, what's missing)
- [ ] 2. Checklist walked (every item ticked or N/A with a reason)
- [ ] 3. Gaps filed as `Items/BI-NNN-*.md` and listed below
- [ ] 4. All Blocker and Must items closed (or accepted with a reason)
- [ ] 5. Summary and outputs saved, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Objective

What works in the lab also works on testers' devices, networks and languages.

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [ ] Critical journeys on real phones (iOS Safari, Android Chrome) and desktop browsers
- [ ] Throttled/slow network and flaky connection runs
- [ ] Manual screen-reader pass (VoiceOver, NVDA) on critical journeys
- [ ] Native-speaker proofreading of ru and es: UI, emails, legal and consent texts
- [ ] Load test at ~10× cohort size on the production-like environment

## Outputs

- Device/browser matrix results
- Load test report

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| — | | | |

## Summary

_Written at step 5._

## Acceptance criteria

- [ ] Every gap is a BI item with a priority
- [ ] No open Blocker items from this task
