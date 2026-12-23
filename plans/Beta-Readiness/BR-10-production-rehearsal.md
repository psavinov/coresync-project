# BR-10 · Production rehearsal on the chosen deployment option

| Field | Value |
|-------|-------|
| **ID** | BR-10 |
| **Type** | Readiness |
| **Status** | ⬜ Not started |
| **Phase** | P2 · Environment & operations |
| **Estimate** | 1.5 d |
| **Depends on** | — |
| **Related tasks** | plan 00 §5, Decomposition-external |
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

- Also check here what finished items left for a real deploy: release tag shown (BI-001), a tab left open across a deploy (BI-003), invite codes set and a sign-up through the link (BI-008), one run of the consistency check (BI-011).

## Objective

Deploy the chosen option (A–D) for real, end to end, before any tester sees it.

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [ ] Choose the deployment option and record the decision
- [ ] Real domain, DNS, TLS (auto-renew), HSTS
- [ ] Staging environment as close to production as possible (same images, config shape, data volume)
- [ ] Secrets provisioned per environment (no dev defaults; SR-17)
- [ ] Deploy, smoke test, redeploy with a change: document the exact procedure
- [ ] Check open items in Decomposition-external that block beta

## Outputs

- Deployment runbook verified by a second run

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| — | | | |

## Summary

_Written at step 5._

## Acceptance criteria

- [ ] Every gap is a BI item with a priority
- [ ] No open Blocker items from this task
