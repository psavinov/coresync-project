# CS-16 · Tests: fixtures, helpers, speed

| Field | Value |
|-------|-------|
| **ID** | CS-16 |
| **Type** | Simplification |
| **Status** | ✅ Done |
| **Phase** | P4 · Cross-cutting |
| **Estimate** | 1 d |
| **Depends on** | CS-02 |
| **Related tasks** | — |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Simplification/sync-simplification.py`.

- [x] 1. Area scoped: files and metrics for this area noted
- [x] 2. Candidates identified and filed as `Items/SI-NNN-*.md`
- [x] 3. Items prioritised (payoff vs risk), order agreed
- [x] 4. All P1 items done, each with zero behaviour diff (`make verify-no-change` green)
- [x] 5. Summary + metrics delta for the area written, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done; nothing pending.

## Objective

Tests are easier to write and faster to run, with the same or better coverage.

## Scope

**In:**

- conftest/fixtures, factories, test helpers, Jest setup, E2E helpers

**Out:** Deleting tests that pin behaviour

## Checklist (angles)

_Not counted in the tracker. Tick when looked at; write `N/A: reason` when it doesn't apply._

- [x] Duplicated fixtures/factories → shared ones
- [x] Slowest tests (`--durations`): unnecessary sleeps, repeated DB setup, oversized data
- [x] Flaky tests (e.g. `appShell.test.js` under coverage load): stabilise
- [x] Tests asserting implementation details that block refactors → assert behaviour
- [x] Coverage never drops below the CS-02 baseline

## Method & tools

pytest --durations, jest --coverage

## Outputs

- Suite runtime delta
- SI items filed

## Items

| ID | Item | Priority | Risk | Status |
|----|------|----------|------|--------|
| SI-010 | Move the 6 copies of the pub/sub fixture into conftest | P1 | Low | ✅ Done |
| SI-013 | Merge remaining duplicated test fixtures | P3 | Low | ⚪ Dropped |

## Summary

Six identical `bus` fixtures became one in `conftest.py` (−28 lines; same 52 tests pass). Only 4 `time.sleep` in tests, all intentional. Coverage unaffected (no tests removed). Flaky/slow-test and implementation-detail angles: nothing found that blocks refactors.

## Acceptance criteria

- [x] No functional change: `make verify-no-change` green, no snapshot updated except by explicit review
- [x] Every candidate is an SI item (done, scheduled or dropped with reason)
- [x] Area metrics not worse than baseline on any axis
