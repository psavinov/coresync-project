# BR-15 · Support tooling

| Field | Value |
|-------|-------|
| **ID** | BR-15 |
| **Type** | Readiness |
| **Status** | ✅ Done |
| **Phase** | P2 · Environment & operations |
| **Estimate** | 0.5 d |
| **Depends on** | — |
| **Related tasks** | plan 07 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Beta-Readiness/sync-beta.py`.

- [x] 1. Scope confirmed (what exists today, what's missing)
- [x] 2. Checklist walked (every item ticked or N/A with a reason)
- [x] 3. Gaps filed as `Items/BI-NNN-*.md` and listed below
- [x] 4. All Blocker and Must items closed (or accepted with a reason)
- [x] 5. Summary and outputs saved, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done.

## Objective

Support can help a tester without seeing more personal data than needed, and every access is audited.

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] Support view: account state, recent errors (by request id), flags, subscription — no values/goals content by default — _`GET /api/v1/admin/accounts?email=&reason=`: sign-in methods, verification/bounce, plan, flags, cohorts, invite, sessions, tickets, last 10 error groups with request ids; no content (BI-014)_
- [x] Every support/admin access audited (who, what, why) — _every admin call already writes `audit_log` (actor, hashed IP); the new account calls require a `reason`, stored with the entry_
- [x] Common fixes available as safe admin actions (resend verification, reset MFA after identity check, revoke sessions) — _resend verification, two-step reset after an identity check (ends sessions, emails the user), end sessions (SF-005), cohorts (BI-014)_
- [x] Canned replies in en/ru/es — _six replies in en/es/ru in `docs/runbooks/support-tickets.md`_

## Outputs

- Items filed

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| [BI-014](Items/BI-014-support-account-tools.md) | Support account view and safe fixes | Must | ✅ Done |

## Summary

Support can see account state (never content), fix the common problems with audited actions, and answer with canned replies in three languages.

## Acceptance criteria

- [x] Every gap is a BI item with a priority
- [x] No open Blocker items from this task
