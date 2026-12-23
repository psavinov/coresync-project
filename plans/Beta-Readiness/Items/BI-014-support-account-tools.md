# BI-014 · Support account view and safe fixes

| Field | Value |
|-------|-------|
| **ID** | BI-014 |
| **Type** | Readiness item |
| **Status** | ✅ Done |
| **Priority** | Must |
| **Area** | Support |
| **Found in** | BR-15 review |
| **Related tasks** | BR-15 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Deferred (after beta start, with reason). Tick each step when it's finished and merged locally; then run `python3 plans/Beta-Readiness/sync-beta.py`.

- [x] 1. Gap confirmed (evidence: what's missing or failing)
- [x] 2. Done (code, config, document or decision)
- [x] 3. Verified on the beta/staging environment (test, drill or check)
- [x] 4. Docs/plans updated, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Commit 6a8013f. No admin UI: the API is used with the admin token during the beta (decision: UI after wave 1 if ticket volume needs it).

## Gap

Staff could list tickets and end sessions, but had no single account-state view and no audited way to resend verification or reset two-step for a locked-out tester.

## Proposal

`GET /admin/accounts?email=&reason=` (state only), `POST /admin/users/<id>/verification-email`, `DELETE /admin/users/<id>/mfa` (ends sessions, emails the user); reason required and written to the audit log; runbook with identity check and canned replies.

## Decision (only for ⚪ Deferred)

Canned replies written in English in the runbook; staff reply in the tester's language (3 languages, ≤150 testers). Identity check for MFA reset: request from the account address plus two of signup month, invite code, one value name.

## Acceptance criteria

No content (values, goals, actions, notes) in the view
Every call audited with a reason
Canned replies in en/es/ru
