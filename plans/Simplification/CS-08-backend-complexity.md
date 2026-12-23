# CS-08 · Backend complexity: long functions, nesting, flags

| Field | Value |
|-------|-------|
| **ID** | CS-08 |
| **Type** | Simplification |
| **Status** | ✅ Done |
| **Phase** | P2 · Backend |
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

Bring the most complex functions down to readable size without changing what they do.

## Scope

**In:**

- Top complexity functions from CS-01 (radon C and worse)

**Out:** any functional change (see README guardrails).

## Checklist (angles)

_Not counted in the tracker. Tick when looked at; write `N/A: reason` when it doesn't apply._

- [x] Long functions → steps: `config._validate` (SI-017)
- [x] Deep nesting: top functions are flat guard sequences; N/A
- [x] Boolean flag parameters: none in the hotspots worth changing
- [x] Exceptions / broad except: the broad excepts found are deliberate ("a queue problem never breaks the snapshot", mailbox readers) and commented
- [x] Repeated config lookups: request-time `current_app.config.get` is the convention; N/A
- [x] Magic numbers: hotspots already use named constants
- [x] Complexity before/after recorded in SI-017

## Method & tools

radon, pytest

## Outputs

- SI items filed (kind: Restructure)

## Items

| ID | Item | Priority | Risk | Status |
|----|------|----------|------|--------|
| SI-017 | Split config._validate (CC 34) into ordered per-concern steps | P1 | Low | ✅ Done |
| SI-026 | Untangle the other complex backend functions | P3 | Medium | ⚪ Dropped |

## Summary

`config._validate` (hotspot #1, CC 34) split into ordered steps: E → B (9), same checks in the same order (SI-017). The other high-CC functions are either flat guard sequences whose order is behaviour (`create_user`) or low-churn (SI-026, dropped). Metrics (radon, backend/src without migrations): functions with CC > 10: 122 → 120, > 20: 18 → 17.

## Acceptance criteria

- [x] No functional change: `make verify-no-change` green, no snapshot updated except by explicit review
- [x] Every candidate is an SI item (done, scheduled or dropped with reason)
- [x] Area metrics not worse than baseline on any axis
