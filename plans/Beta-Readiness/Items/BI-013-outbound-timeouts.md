# BI-013 · Bounded waits on outbound calls and graceful stop

| Field | Value |
|-------|-------|
| **ID** | BI-013 |
| **Type** | Readiness item |
| **Status** | ✅ Done |
| **Priority** | Must |
| **Area** | Reliability |
| **Found in** | BR-02 audit |
| **Related tasks** | BR-02 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Deferred (after beta start, with reason). Tick each step when it's finished and merged locally; then run `python3 plans/Beta-Readiness/sync-beta.py`.

- [x] 1. Gap confirmed (evidence: what's missing or failing)
- [x] 2. Done (code, config, document or decision)
- [x] 3. Verified on the beta/staging environment (test, drill or check)
- [x] 4. Docs/plans updated, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Commit fdaba62. Already bounded before: SMTP, app Redis (2 s), Stripe, webhooks, AI adapters.

## Gap

Google ID-token key fetch used google-auth's default 120 s timeout; IMAP (bounce/support mailboxes) had none; the scheduler's Redis lock client and Mongo socket reads had none; compose killed API and worker after 10 s.

## Proposal

Bounded transport for Google (5 s, shared session; a fetch failure reads as an invalid credential); IMAP 30 s; scheduler Redis 5 s; Mongo connect 5 s and socket 60 s (`MONGO_SOCKET_TIMEOUT_MS`); `stop_grace_period` 35 s API, 60 s worker.

## Decision (only for ⚪ Deferred)

Mongo socket timeout 60 s (long enough for the nightly analytics and consistency scans, short enough to free a hung request).

## Acceptance criteria

Every outbound call has an explicit timeout
Tests cover the Google transport and Mongo client options
