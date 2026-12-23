# BR-14 · Operations readiness and release process

| Field | Value |
|-------|-------|
| **ID** | BR-14 |
| **Type** | Readiness |
| **Status** | ⬜ Not started |
| **Phase** | P2 · Environment & operations |
| **Estimate** | 0.5 d |
| **Depends on** | BR-04, BR-10 |
| **Related tasks** | SR-20 |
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

Someone gets woken up for the right things, and releases are boring.

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [ ] Alerts routed to a person (on-call, even if it's one person) with quiet hours policy
- [ ] Incident runbook: severity levels, who decides, how testers are told
- [ ] Simple status page (self-hosted or static)
- [ ] Release process: version numbers, changelog for testers, feature freeze before each wave, release checklist

## Outputs

- Release checklist

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| — | | | |

## Summary

_Written at step 5._

## Acceptance criteria

- [ ] Every gap is a BI item with a priority
- [ ] No open Blocker items from this task
