# I-13.01 · Security headers on the API

| Field | Value |
|-------|-------|
| **ID** | I-13.01 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | — |
| **Source** | [`13-security-privacy-compliance.md`](../../13-security-privacy-compliance.md) §13.3 Security headers |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Flask `after_request`: `X-Content-Type-Options`, `Referrer-Policy`, `Permissions-Policy`, COOP/CORP, HSTS (when TLS)
- [x] 2. Tests
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done: `backend/src/util/security_headers.py` (nosniff, Referrer-Policy, Permissions-Policy, COOP same-origin, CORP same-site, strict JSON-only CSP + X-Frame-Options DENY; HSTS only over HTTPS outside dev, honours X-Forwarded-Proto with TRUST_PROXY). Registered in `app_factory.py`.
- Tests: `backend/test/test_security_headers.py`.

## Value

Closes the open FE-17 item for the API: browsers get nosniff, referrer, permissions and isolation policies.

## Acceptance criteria

- [x] Headers present on every response

