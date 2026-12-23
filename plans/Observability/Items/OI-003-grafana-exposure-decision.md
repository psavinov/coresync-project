# OI-003 · Decide how admins reach production Grafana (proxy + SSO vs VPN/SSH only)

| Field | Value |
|-------|-------|
| **ID** | OI-003 |
| **Type** | Observability item |
| **Status** | ✅ Done |
| **Priority** | Must |
| **Area** | Grafana |
| **Found in** | OB-19 |
| **Related tasks** | OB-19, BR-04, SR-19 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Deferred (with reason). Tick each step when it's finished and merged locally; then run `python3 plans/Observability/sync-observability.py`.

- [x] 1. Gap confirmed (evidence: what's missing or failing)
- [x] 2. Done (code, config, document or decision)
- [x] 3. Verified on the monitoring stack (test, query or dashboard check)
- [x] 4. Docs/plans updated, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- (OB-19): both options are built and switchable without code changes, so the decision is only configuration. (a) `GRAFANA_HOST` → the proxy serves Grafana on that host name with TLS (`proxy/20-grafana-vhost.sh`); Google SSO via `GRAFANA_GOOGLE_*` and the role rule from `bootstrap.py role-path`. (b) same plus `GRAFANA_ALLOW_CIDRS` (VPN subnet or tunnel source): other sources get 403. Port 3001 is never published by the prod override. Verified on a throwaway stack (anonymous → login, Basic auth 403 at the edge, allow-list 403). **Waiting for the owner:** which option, the DNS name and certificate, a Google OAuth client for Grafana, the admin e-mails per team. Google sign-in itself (and "wrong-domain account refused") can only be tested with that client.
- **Owner decision: a private host** (option b); the owner sets up the host name, certificate, network access and OAuth client. Closed.

## Gap

OB-19 can't finish without the owner's choice, and the default (anonymous access, port published) must never reach production.

## Proposal

Recommend: own host name behind the existing proxy with TLS and Google OAuth limited to named admin accounts; keep VPN/SSH-tunnel as the fallback if no host name is available at tier 1. Needs: DNS name, Google OAuth client for Grafana, list of admin e-mails and their teams.

## Decision (only for ⚪ Deferred)

—

## Acceptance criteria

- [x] Decision recorded and the linked task updated
