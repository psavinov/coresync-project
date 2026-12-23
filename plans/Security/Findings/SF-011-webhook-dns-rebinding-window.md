# SF-011 · Webhook delivery checks the host's addresses, then lets `requests` resolve it again (DNS rebinding window)

| Field | Value |
|-------|-------|
| **ID** | SF-011 |
| **Type** | Security finding |
| **Status** | ✅ Fixed |
| **Severity** | Low |
| **Fix now** | Yes: pinned-IP transport, tested with a fake resolver |
| **Area** | Backend · webhooks (SSRF) |
| **Found in** | SR-07 (manual) |
| **Reference** | ASVS V1.3.6 (SSRF), CWE-918, CWE-367 |
| **Related tasks** | SR-07, SR-19, plan 15 (webhooks) |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Fixed · ⚪ Accepted (risk accepted / false positive, with rationale below). Tick each step when it's finished and merged locally; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Confirmed (PoC / failing test / config evidence)
- [x] 2. Fix (or decision recorded for ⚪)
- [x] 3. Regression test
- [x] 4. Retested, docs/plans updated (ASVS sheet, RoPA, threat model as relevant), finding closed

### Resume notes

- **Fixed** — commit d222571: `check_url` returns the approved addresses; `_post` connects to `addresses[0]` through a urllib3 pool (host = the IP, `server_hostname`/`assert_hostname` = URL host, certifi CAs, no redirects/retries), so no second DNS lookup. Tests: rebinding resolver (public → private) is resolved once and the request goes to the public IP; real transport test with a guarded `getaddrinfo` and a local server (Host header kept). Live check: pinned IP + SNI works against example.com; a wrong IP is refused with SSLError. Threat model N6 → mitigated.
- Decision (owner, REPORT.md §3): Fix.
- Not fixed in the review pass: pinning the connection to the checked address changes the HTTP transport (new code path, TLS/SNI handling); needs its own change + test.

## Description

`webhooks/service.py` `deliver()` calls `check_url()` (resolves the host, refuses non-global addresses), then
`requests.post(url)` resolves the host again. A hostname with a short TTL can answer a public address to the check and
an internal one to the connect.

## Impact

Blind-ish SSRF from the worker: a POST with the signed event JSON, and the first `RESPONSE_EXCERPT` chars of the reply
are stored and shown in the owner's delivery log. Strongly mitigated: outside dev only `https` is allowed and
`requests` verifies certificates, so an internal target must present a certificate valid for the attacker's hostname;
plain-HTTP internal services (Mongo, Redis, Prometheus, Mailpit…) can't be reached in production config. Needs the
webhooks plan feature. Likelihood low × impact medium → Low.

## Steps to reproduce / evidence

Code reading: `check_url(hook["url"], …, resolve=resolve)` then `_post(hook["url"], …)` → `requests.post(url, …)`
(`webhooks/service.py:252-256`, `:230-232`). Not exercised against a live resolver (rules of engagement).

## Expected

The connection goes to an address that passed the check (or through an egress proxy that enforces the same rule).

## Analysis

Fix options: (a) resolve once, check, and connect to that IP with the original `Host` header and SNI/cert hostname
(a small `HTTPAdapter` overriding the pool's connection host, or `urllib3` `server_hostname`); (b) route worker egress
through an allowlisting proxy (e.g. smokescreen) — also covers future outbound features. (b) fits SR-19.

## Acceptance criteria

- [x] A resolver that flips public → private between check and connect never yields a connection to the private address (test with a fake resolver/adapter)
