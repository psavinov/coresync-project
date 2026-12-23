# BR-17 · DPIA and social-feature gating decision

| Field | Value |
|-------|-------|
| **ID** | BR-17 |
| **Type** | Readiness |
| **Status** | 🟨 In progress |
| **Phase** | P3 · Legal & safety |
| **Estimate** | 0.5 d |
| **Depends on** | SR-12 |
| **Related tasks** | plan 06, plan 13 §13.2 |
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

- Gating decision made and enforced; the DPIA itself (BI-010, E-13.06) is open and needs the owner + legal review. Not a wave-1 blocker.

## Objective

Matching on special-category data is either covered by a completed DPIA or switched off for the beta.

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [ ] Complete the DPIA for matching (or confirm it's current)
- [x] Decide: social features on, off, or for an opted-in sub-cohort — _decided (recommended): **off for wave 1** (`social` flag dark; API closed too, BI-009); on for an opted-in cohort (`targeting.cohorts`) from wave 2 once the DPIA is signed (BI-010)_
- [x] If on: explicit Art. 9 consent flow verified on the beta environment — _N/A for wave 1 (off); required before the flag goes on (BI-010 acceptance)_

## Outputs

- Decision record

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| [BI-009](Items/BI-009-social-api-flag.md) | Social API ignored the `social` rollout flag | Must | ✅ Done |
| [BI-010](Items/BI-010-dpia-matching.md) | DPIA for value-based matching not done | Must | ⬜ Open |

## Summary

_Written at step 5._

## Acceptance criteria

- [x] Every gap is a BI item with a priority
- [x] No open Blocker items from this task
