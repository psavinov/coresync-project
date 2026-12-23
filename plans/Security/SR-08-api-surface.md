# SR-08 · API surface: CORS, rate limits, errors, versioning, integrations, mobile

| Field | Value |
|-------|-------|
| **ID** | SR-08 |
| **Type** | Review |
| **Status** | ✅ Done |
| **Phase** | P2 · Application surface |
| **Estimate** | 0.5 d |
| **Depends on** | SR-06 |
| **Standards** | ASVS V4 (API), OWASP API Top 10 API4/API8/API9/API10 |
| **Related tasks** | plan 15, B-019, B-021 |
| **Owner** | Claude (review pass) |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Scope confirmed: code paths, routes and data listed
- [x] 2. Review checklist walked (every item ticked or marked N/A with a reason)
- [x] 3. Suspected issues verified (PoC, test or config evidence)
- [x] 4. Findings filed as `Findings/SF-NNN-*.md` and listed below
- [x] 5. Summary written, outputs saved, review marked ✅

### Resume notes

- Done. One Info finding (SF-012); body/depth limits were fixed under SR-07 (SF-010).

## Objective

The API as a whole is hard to abuse: tight CORS, consistent limits, no information leakage, no forgotten endpoints.

## Scope

**In:**

- `/api/v1/*`, events service, webhooks (Stripe, email provider, inbound mail), mobile/integration endpoints, health/metrics endpoints

**Out:** see README rules of engagement.

## Review checklist

- [x] CORS: exact origin allowlist, no reflected origin with credentials, no `null` → flask-cors with the parsed `CORS_ORIGINS` list; probed with an app on `https://app.coresync.test`: suffix (`…test.evil.io`), prefix (`evilapp.…`), scheme (`http://`) and `null` all get no ACAO; the listed origin gets ACAO + credentials. `*` refused outside dev (`config.py`). `null` would only match if an operator listed it literally
- [x] Rate limits on every expensive or sensitive route; limits keyed sensibly behind the proxy (trusted `X-Forwarded-For` only) → per-IP sliding window (Redis, fails open) on all auth, public beacons, AI drafts (+ daily RBAC quota), invites, messages, blocks, reports, export (3/h), import, avatar, webhooks, support; matches use a per-day quota; staff 60/min per user. `ProxyFix(x_for=1)` only with `TRUST_PROXY`, and nginx appends `$proxy_add_x_forwarded_for`, so the client can't choose its key. Authenticated CRUD and `GET /users/<id>/report` have no per-route limit: bounded by the caller's own (plan-capped) data, acceptable
- [x] Pagination caps; no unbounded list/export queries → `page_limit` clamps to `MAX_LIMIT`; staff lists clamp (audit, errors, CSP, jobs, tickets, reports); social boxes/contacts capped (`BOX_LIMIT`, `LIST_LIMIT`); `?all=true` on values/goals/actions returns the caller's own rows only (plan limits cap them); export is rate-limited
- [x] Errors: no stack traces, query text, internal ids or versions; consistent problem format → every error goes through `register_error_handlers`: `{code, message, error, request_id}`; unhandled → generic 500 + error tracking; 404/405 JSON (probed); `FLASK_DEBUG` refused without DEV_MODE; readiness check failures log only the exception class; `server_tokens off` on the proxy
- [x] Inventory drift: undocumented, debug, old-version or test routes reachable in production config → dev email preview only with DEV_MODE (`app_factory.py:172`); `/docs` + `/openapi.json` default off outside dev (`api_docs`); legacy unversioned aliases are the same views (same decorators, covered by the matrix test, `TEST_API_PATHS=legacy`); dormant `/auth/fb` → SF-004; no test routes
- [x] `/health`, `/metrics`, Prometheus, Grafana, Mailpit, admin UIs not publicly reachable → `/metrics` needs `METRICS_TOKEN` outside dev (constant-time compare) and the edge proxy 404s it; `/health/live|ready` are public but return only `ok/error/skipped` per check; monitoring/analytics UIs exist only in the local compose stack, **which binds every port on all interfaces → SF-012 (Info)**
- [x] Webhooks: signature verified with raw body, timestamp tolerance, replay protection, idempotent processing → no inbound HTTP webhooks exist (no Stripe yet, SR-13); inbound mail is pulled over IMAP and bounces need a VERP HMAC (B-020). Outgoing webhooks sign `timestamp.body` (HMAC-SHA256) with a tolerance window and a per-delivery id for receiver dedup (`webhooks/service.py` `sign`/`verify`)
- [x] Third-party API keys/integration tokens: scoped, revocable, stored hashed → no user API keys; calendar feed token stored as sha256 (+ Fernet copy to show it), rotate/revoke; webhook signing secrets sealed with `WEBHOOK_ENCRYPTION_KEY` (must be reversible to sign), rotatable; native refresh tokens hashed per session
- [x] HTTP method override / verb tampering, content-type confusion (form vs JSON) don't bypass CSRF or validation → `X-HTTP-Method-Override` ignored (probe: POST still creates); JSON handlers need `application/json` (`text/plain` and form bodies → 400), so no simple cross-site form can reach them; cookie routes need `X-CoreSync-Client` + allowed Origin (cross-origin `text/plain` refresh → 403); 405 on wrong verbs
- [x] Security headers on all API responses incl. errors (B-021 regression) → probed 404, 405 and 400: `Content-Security-Policy: default-src 'none'; frame-ancestors 'none'…`, `X-Content-Type-Options`, `X-Frame-Options: DENY`, `Cache-Control: no-store`; HSTS added on HTTPS outside dev (`security_headers.py:30`); `test_security_headers.py`

## Method & tools

ZAP API scan with OpenAPI, curl scripts

## Outputs

- Findings filed: SF-012 (Info); SF-010 (filed under SR-07) covers body/depth limits

## Findings

| ID | Finding | Severity | Status |
|----|---------|----------|--------|
| [SF-012](Findings/SF-012-local-stack-ports-all-interfaces.md) | Local compose publishes Mongo/Redis/Mailpit/monitoring on all interfaces | Info | ⬜ Open |
| [SF-010](Findings/SF-010-no-app-body-size-json-depth-limit.md) | (from SR-07) no app-level body size / JSON depth limit | Low | ✅ Fixed |

## Summary

**Covered:** CORS behaviour (probed), rate-limit coverage and keying, pagination, error format, route drift,
operational endpoints, webhook signing, token storage, verb/content-type tampering, headers on error responses.

**Solid:** strict CORS with config guards, consistent JSON error envelope with security headers everywhere, dev-only
surfaces switched off by config, `/metrics` token-gated and not routed at the edge.

**Observations (no finding):** public `/health/ready` pings Mongo/Redis per call without a rate limit (cheap; keep it
off the public edge or cache it if abused); legacy unversioned aliases should be removed when the I-15.01 window ends.

**Not done:** ZAP API scan with the OpenAPI spec (SR-24).

## Acceptance criteria

- [x] Every checklist item is ticked or N/A with a reason
- [x] Every confirmed issue has an SF file; no finding lives only in notes
- [x] Outputs saved and linked above
