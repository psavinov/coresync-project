# BR-11 · Email deliverability

| Field | Value |
|-------|-------|
| **ID** | BR-11 |
| **Type** | Readiness |
| **Status** | ⬜ Not started |
| **Phase** | P2 · Environment & operations |
| **Estimate** | 0.5 d |
| **Depends on** | BR-10 |
| **Related tasks** | plan 11 |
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

Verification, reset and notification emails land in the inbox, not spam.

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [ ] SPF, DKIM, DMARC (start `p=none` with reports, then tighten) for the sending domain
- [ ] Reverse DNS / provider setup; warm-up plan for volume
- [ ] Test inbox placement at Gmail, Outlook, Yandex, iCloud (ru/es audiences)
- [ ] Bounce/complaint handling live (B-020)
- [ ] List-Unsubscribe headers on non-transactional mail

## Outputs

- Items filed

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| — | | | |

## Summary

_Written at step 5._

## Acceptance criteria

- [ ] Every gap is a BI item with a priority
- [ ] No open Blocker items from this task
