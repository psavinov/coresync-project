# BR-13 · Cost caps and quota alerts

| Field | Value |
|-------|-------|
| **ID** | BR-13 |
| **Type** | Readiness |
| **Status** | 🟨 In progress |
| **Phase** | P2 · Environment & operations |
| **Estimate** | 0.25 d |
| **Depends on** | BR-10 |
| **Related tasks** | plans 11, 16 |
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

- in-code quotas and alerts done. For the owner: set spending caps in the hosting, email-relay and storage accounts and write the monthly estimate for ≤150 testers once the providers are chosen (BR-10).

## Objective

A bug or abuse can't produce a surprise bill.

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [ ] Hard/soft spending caps on AI provider, email sending, hosting, storage
- [x] Per-user and global quotas in code (AI tokens, emails/day) with alerts at 50/80/100% — _cost visibility exists: AI cost counters, `AiCostBudgetBurn` (placeholder USD 10/day) and the AI coach dashboard (OB-07, OB-14, OB-18); the real caps are still open_ — _AI: per-user daily drafts 3/10/30 by plan (billing flag work), and the beta runs the in-house rules engine, so provider cost is 0; `AiCostBudgetBurn` stays at USD 10/day for the case a paid provider is switched on. Email: per-user rate limits on every email trigger (verification, reset, support), new `EmailVolumeHigh` alert (> 300 sent/hour, commit 9f89eac)_
- [ ] Monthly cost estimate for the cohort size; dashboard or weekly check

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
