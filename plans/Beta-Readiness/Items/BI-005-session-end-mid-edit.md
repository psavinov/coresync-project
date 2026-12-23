# BI-005 · A session that ends while an editor is open drops the typed text

| Field | Value |
|-------|-------|
| **ID** | BI-005 |
| **Type** | Readiness item |
| **Status** | ⚪ Deferred |
| **Priority** | Should |
| **Area** | Frontend · auth |
| **Found in** | BR-05 |
| **Related tasks** | BR-05 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Deferred (after beta start, with reason). Tick each step when it's finished and merged locally; then run `python3 plans/Beta-Readiness/sync-beta.py`.

- [x] 1. Gap confirmed (evidence: what's missing or failing)
- [ ] 2. Done (code, config, document or decision)
- [ ] 3. Verified on the beta/staging environment (test, drill or check)
- [ ] 4. Docs/plans updated, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Gap

The access token is renewed on a timer and when the tab regains focus, so normal use is fine. But a 401 (refresh cookie expired after long inactivity, or "log out everywhere" from another device) logs out at once and unmounts an open editor with its unsaved text.

## Proposal

On a 401 for an authenticated call, try one refresh and replay the request before logging out; and keep the open editor's fields in `sessionStorage` until saved, restoring them after login. ≈0.5 d.

## Decision (only for ⚪ Deferred)

Rare in a friends-and-family wave (30-day refresh cookie; the timer and focus refresh cover daily use). Before wave 2. Accepted by Claude for the owner, (recommended).

## Acceptance criteria

- [ ] A 401 with a valid refresh cookie replays the call without logging out
- [ ] Text typed before a forced logout is offered back after logging in again
