# SI-023 · Remaining backend jscpd clones that only look alike

| Field | Value |
|-------|-------|
| **ID** | SI-023 |
| **Type** | Simplification item |
| **Status** | ⚪ Dropped |
| **Kind** | Merge |
| **Priority** | P3 |
| **Risk** | Low |
| **Area** | Backend |
| **Found in** | CS-07 (jscpd) |
| **Related tasks** | CS-07 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Dropped (reason below). Tick each step when it's finished and merged locally; then run `python3 plans/Simplification/sync-simplification.py`.

- [ ] 1. Safety net confirmed: behaviour of the touched code is pinned by tests (add characterization tests first if not)
- [ ] 2. Refactor done (one commit `[SI-023] …`; moves/renames separate from logic edits)
- [ ] 3. Equivalence verified: `make verify-no-change` green, no snapshot changed
- [ ] 4. Docs/conventions updated, metrics noted, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Current state

After SI-016/019/021 the remaining clones: `email_delivery/bounces.read_mailbox` vs `support/inbound.read_mailbox`; the body of `list_csp_reports` vs `list_errors`; the counting prelude of `suggestions/events.update_popularity` vs `acceptance_report`.

## Proposed change

None.

## Why it's behaviour-preserving

n/a

## Payoff

n/a

## Decision (only for ⚪ Dropped)

README guardrail 6. The mailbox readers differ in outcome handling (`extend` vs `append`), log text and what happens to a failed message, and belong to different features. The two admin lists use different collections, filters and projections (only the paging parse was shared, done in SI-019). The suggestions blocks are 4 lines inside a write path and a read-only report that evolve separately.

## Acceptance criteria

- [ ] No functional change (API, UI, data, side effects, config, performance)
