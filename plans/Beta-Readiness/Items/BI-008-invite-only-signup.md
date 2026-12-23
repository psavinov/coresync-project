# BI-008 · Sign-up open to anyone: no invite codes or waves

| Field | Value |
|-------|-------|
| **ID** | BI-008 |
| **Type** | Readiness item |
| **Status** | ✅ Done |
| **Priority** | Must |
| **Area** | Backend · auth / Frontend · sign-up |
| **Found in** | BR-19 |
| **Related tasks** | BR-19, BR-20 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Deferred (after beta start, with reason). Tick each step when it's finished and merged locally; then run `python3 plans/Beta-Readiness/sync-beta.py`.

- [x] 1. Gap confirmed (evidence: what's missing or failing)
- [x] 2. Done (code, config, document or decision)
- [ ] 3. Verified on the beta/staging environment (test, drill or check)
- [x] 4. Docs/plans updated, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done; set the codes on the beta environment (BR-10).

## Gap

Anyone who found the site could create an account: no way to limit the beta to invited people or admit waves of a planned size.

## Proposal

Done: `SIGNUP_INVITE_CODES="CODE:LIMIT,…"` makes sign-up invite-only (email and Google). `GET /signup/options` tells the form; the form asks for the code (en/es/ru), prefilled from `/?invite=CODE`, which also opens Sign up. Places are counted atomically (`signup_invites`), given back when the account isn't created, and the code is kept on the user (`invite_code`) per wave. Malformed config stops the API at start. 0.5 d.

## Decision (only for ⚪ Deferred)

—

## Acceptance criteria

- [x] Backend tests `test_beta_invites.py`; SPA tests (auth-forms, betaInvite)
- [ ] `SIGNUP_INVITE_CODES` set on the beta environment (BR-10) and a sign-up with the link checked there
