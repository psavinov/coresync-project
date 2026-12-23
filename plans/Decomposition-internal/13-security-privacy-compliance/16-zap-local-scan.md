# I-13.16 · OWASP ZAP scan locally (Docker)

| Field | Value |
|-------|-------|
| **ID** | I-13.16 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-12.03 |
| **Source** | [`13-security-privacy-compliance.md`](../../13-security-privacy-compliance.md) §13.4 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `make zap`: ZAP baseline + authenticated full scan against compose
- [x] 2. Triage findings
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `make zap` → `scripts/zap-scan.sh` on the E2E stack (rate limits off there): ZAP baseline of the `web` image (new `WEB_PORT`, 18080 in e2e.env) + authenticated active API scan from an OpenAPI doc generated from the Flask routes (`scripts/zap/openapi_spec.py`: seeded user/value/goal/action, Bearer via `ZAP_AUTH_HEADER_VALUE`; logout, password change, session revocation and account deletion left out; seeded data removed afterwards). Reports in `build/security/zap/`; gate = no High alert; accepted findings with reasons in `scripts/zap/rules.tsv`. ZAP `-z` options split on spaces, so headers go through the env vars, not the replacer.
- Real findings fixed: 500 on `/auth/forgot` with non-string / NUL email; 500 on value PATCH with NUL in the title (both Mongo `$regex`); admin 401/403 returned as text/html (decorator order); CSP report directive values now validated. Single-line text types reject control characters, `LongText` rejects NUL, `Email` rejects control characters.
- Not scanned: `/events/*` SSE, the SPA's JS-driven flows (no AJAX spider; the E2E suite covers them). Takes ≈ 15 min; not in `make check`.

## Value

Finds common web vulnerabilities by attacking our own local stack.

## Acceptance criteria

- [x] No high findings open (`make zap`: 0 High; triage in `docs/security/zap-triage.md`)

