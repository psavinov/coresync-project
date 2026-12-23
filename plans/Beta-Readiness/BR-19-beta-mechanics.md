# BR-19 · Beta programme mechanics

| Field | Value |
|-------|-------|
| **ID** | BR-19 |
| **Type** | Readiness |
| **Status** | ✅ Done |
| **Phase** | P4 · Beta programme & product |
| **Estimate** | 0.75 d |
| **Depends on** | BR-10 |
| **Related tasks** | plan 14 |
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

- Done. Depends on BR-10 only for setting the codes in production.

## Objective

Control who gets in, what they see, and how they reach us.

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] Invite codes or waitlist with admission in waves; planned cohort sizes — _BI-008: invite codes with limits (`SIGNUP_INVITE_CODES`), link `/?invite=CODE`; waves 1/2/3 = ≤20/≤50/≤150 (docs/beta.md)_
- [x] Feature flags define the beta feature set; kill switch per risky feature (social, AI, billing) — _docs/beta.md table. Kill switches: billing `BILLING_ENABLED`, AI `AI_DISABLED`/`ai_kill_switch`, social `social` flag (now also closes the API, BI-009)_
- [x] Billing in beta: off, test mode, or real with discounts (decide) — _decided: off (E-10, `BILLING_ENABLED=false`); Free for everyone, paid plans shown as "Coming soon!"_
- [x] Support mailbox with stated response time; in-app feedback widget routed to a triage routine — _`SUPPORT_EMAIL`; 2 working days (1 when blocked); in-app "Send feedback" → support tickets; daily triage (docs/beta.md)_
- [x] Known-issues page; tester onboarding email — _decided: no separate page; known issues go in the welcome email and What's new. Welcome email in en/es/ru in docs/beta.md_
- [x] Data reset policy at beta end communicated up front — _decided: no reset; data carries over to launch; export/delete any time; 30 days' notice if a reset is ever needed (docs/beta.md; goes into beta terms, BR-16)_

## Outputs

- Items filed

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| [BI-008](Items/BI-008-invite-only-signup.md) | Sign-up open to anyone: no invite codes or waves | Must | ✅ Done |
| [BI-009](Items/BI-009-social-api-flag.md) | Social API ignored the `social` rollout flag | Must | ✅ Done |

## Summary

Beta mechanics decided and written down in `docs/beta.md` (recommended defaults): Free only, invite codes per wave (≤20/≤50/≤150), Community off in wave 1, support within 2 working days, no data reset. Built invite-only sign-up (BI-008) and made the `social` flag a real kill switch on the API (BI-009). On the beta environment: set `SIGNUP_INVITE_CODES` (BR-10).

## Acceptance criteria

- [x] Every gap is a BI item with a priority
- [x] No open Blocker items from this task
