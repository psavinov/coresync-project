# CS-19 · Verification, metrics delta and report

| Field | Value |
|-------|-------|
| **ID** | CS-19 |
| **Type** | Simplification |
| **Status** | ✅ Done |
| **Phase** | P5 · Verify & close |
| **Estimate** | 0.5 d |
| **Depends on** | all |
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

- —

## Objective

Show that nothing changed for users and how much simpler the code got.

## Scope

**In:**

- All CS tasks and SI items

**Out:** any functional change (see README guardrails).

## Checklist (angles)

_Not counted in the tracker. Tick when looked at; write `N/A: reason` when it doesn't apply._

- [x] `make verify-no-change`: full suites, contract replay, visual and i18n baselines, email/job snapshots — all zero diff (green; visual: 0 pixel diffs vs screenshots recorded on c93456e — the committed baselines are stale since I-09.23, B-038; E2E: same 11 failures before and after, B-038/B-039)
- [x] Perf: endpoint p95, bundle size, suite runtime not worse than baseline (k6 before/after on the same stack; bundle ≤; suites faster)
- [x] Rerun CS-01 metrics; table of deltas (LOC, complexity, duplication, deps, dead code) (`metrics/after/`, REPORT.md)
- [x] Every SI closed as ✅ Done or ⚪ Dropped with reason (28 done, 14 dropped; SI-022 and SI-036 done in this wrap-up)
- [x] Keep guards permanent: complexity/duplication thresholds in lint, knip/vulture in `make lint` (complexity: SI-041; knip/vulture/jscpd gates dropped, SI-042)
- [x] Write `Simplification/REPORT.md`

## Method & tools

—

## Outputs

- [`REPORT.md`](REPORT.md)
- `metrics/after/` (collect.sh now also skips `backend/test/contract/` and git-ignored e2e/load artefacts)
- Bugs filed: B-038, B-039

## Items

| ID | Item | Priority | Risk | Status |
|----|------|----------|------|--------|
| SI-041 | Cap function complexity in lint at today's maximum | P1 | Low | ✅ Done |
| SI-042 | Make knip, vulture and jscpd permanent lint gates | P3 | Low | ⚪ Dropped |
| SI-022 | (CS-07) action cascade, wrapped up here | P2 | Low | ✅ Done |
| SI-036 | (CS-12) typed API modules, wrapped up here | P2 | Medium | ✅ Done |

## Summary

Nothing observable changed: `make verify-no-change` green, no baseline re-recorded; visual (0 pixel diffs), E2E (identical failures) and k6 (p95 not worse) compared on the pre-plan code (c93456e) and HEAD on the same stack. Code: backend src −48 LOC, frontend src −101 (plus the 110-file vendored template), backend clones 6 → 2, frontend 14 → 9, frontend import cycles 2 → 0, knip unused exports 22 → 6, typed API modules 5 → 19, suites faster. Complexity ceilings now enforced in lint (SI-041). All 42 items closed (28 done, 14 dropped with reasons). Details: [REPORT.md](REPORT.md).

## Acceptance criteria

- [x] No functional change: `make verify-no-change` green, no snapshot updated except by explicit review
- [x] Every candidate is an SI item (done, scheduled or dropped with reason)
- [x] Area metrics not worse than baseline on any axis
