# BR-04 · Observability in code

| Field | Value |
|-------|-------|
| **ID** | BR-04 |
| **Type** | Readiness |
| **Status** | ✅ Done |
| **Phase** | P1 · Code readiness |
| **Estimate** | 0.5 d |
| **Depends on** | — |
| **Related tasks** | SR-20, plan 12 |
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

- Done.

## Objective

When a beta tester says "it broke", we can find the request, the error and the cause in minutes.

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] Request id generated at the edge, propagated to logs, jobs, outbound calls and shown in user-facing error messages — _already in place (I-12.11): reused or generated per request, `X-Request-ID` header, in every log line and JSON error, shown to users as "Error ID" (toasts), carried into jobs as `correlation_id`. Outbound calls (AI, email, Stripe) don't carry it: N/A, providers don't log it; our log line for the call has it_
- [x] Structured logs with consistent fields (route, user pseudonym, latency, status) — _`LOG_FORMAT=json`: request_id, route template, method, status, duration_ms, HMAC user hash; redaction filter (I-12.11)_
- [x] Metrics per endpoint (rate, errors, duration) and per job; dashboards exist — _OB-03/04/15/16: 21 dashboards, `docs/observability/dashboards.md`_
- [x] Frontend errors captured (self-hosted error tracking or a reporting endpoint) with release version and source maps kept private — _`/api/v1/client-errors` with release and request id; stacks de-minified server-side from `SOURCEMAP_DIR`; Vite builds `sourcemap: 'hidden'` (no public `.map` links). New error boundary reports render errors too (BI-002)_
- [x] Release version visible in API (`/version`) and SPA (footer/about) — _BI-001: `GET /version`, `/health/live`, footer_
- [x] Alert rules for 5xx rate, job failures, queue backlog, SSE errors — _OB-14: 71 rules with promtool tests, `docs/observability/alerts.md`; production Prometheus/Alertmanager OB-20_

## Outputs

- Request-id walkthrough documented

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| [BI-001](Items/BI-001-release-version-visible.md) | Release version not visible in the API or the SPA | Must | ✅ Done |
| [BI-006](Items/BI-006-legacy-build-in-repo.md) | Old committed frontend build (with source maps) in backend/src/frontend | Could | ✅ Done |

## Summary

Observability in code was already strong (request ids, JSON logs, metrics, 71 alert rules, client error reports). Two gaps fixed: the running build is now visible (`/version`, `/health/live`, footer; BI-001) and a dead committed build with source maps was removed (BI-006). Left for BR-14: the deploy must set a real release tag (`VITE_RELEASE`, which also feeds `APP_VERSION`).

## Acceptance criteria

- [x] Every gap is a BI item with a priority
- [x] No open Blocker items from this task
