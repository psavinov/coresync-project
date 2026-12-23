# OB-22 · Web vitals beacon endpoint (Should)

| Field | Value |
|-------|-------|
| **ID** | OB-22 |
| **Type** | Observability task |
| **Status** | ✅ Done |
| **Phase** | P1 · Technical metrics |
| **Estimate** | 0.75 d |
| **Depends on** | OB-02, OB-10 (consent decision) |
| **Related tasks** | OB-08, BR-05, SR-09, SR-21 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Observability/sync-observability.py`.

- [x] 1. Scope confirmed against the code and the Metrics-Catalog (what exists, what's missing)
- [x] 2. Implemented (code/config/dashboards)
- [x] 3. Tests added (unit, cardinality guard, promtool, dashboard lint as relevant)
- [x] 4. Verified on the `monitoring` stack (series count measured, queries return data)
- [x] 5. Docs and Metrics-Catalog updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done in commit `[OB-22]` (7543e8f). Nothing open.

## Objective

Know whether real users get slow pages (LCP, INP, CLS, TTFB) per SPA section, through an endpoint that can't be abused to inflate series, inject labels or track anyone. Split from OB-08 because it is the plan's only new **public, unauthenticated write endpoint**; the rest of OB-08 is config.

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] SPA reports LCP, INP, CLS, TTFB (the `web-vitals` library, digest-free npm dep added through the hashed lock) once per page view via `navigator.sendBeacon` to `/api/v1/telemetry/vitals`; sampled (e.g. 25 %, setting) to cap load — _`src/util/webVitals.js`, `web-vitals` 6.2.3 (lockfile integrity hash), dynamic import after consent; `VITE_WEB_VITALS_SAMPLE_RATE` (default 0.25). Sent with `fetch` + `keepalive` + `credentials: 'omit'` instead of `sendBeacon` (which always sends cookies and can't send JSON cross-origin), at page hide / pagehide, each metric once per page view_
- [x] Endpoint: no cookies read or set, no auth, no user id, no IP stored or logged; strict JSON schema (`metric` from the 4-value enum, `route_group` from the fixed list of ≈ 12 SPA sections, numeric `value` clamped to a sane range); body ≤ 1 KB; anything else → 400 and counted as `coresync_web_vitals_rejected_total{reason}` (schema, size, rate_limited) — _`controller/telemetry_controller.py`: one beacon carries all four metrics `{route_group, metrics: {LCP, INP, CLS, TTFB}}`; ms clamped to 0–60 s, CLS to 0–10; NaN/Infinity/bool refused; `application/json` required_
- [x] Rate limit by IP at the limiter (named limiter `telemetry_vitals`, counted in OB-03's limiter metric); CORS same-origin only; CSRF not needed (no state, no cookie), documented — _30/min per IP; same-origin enforced by requiring `application/json` (cross-site → CORS preflight, only `CORS_ORIGINS` pass); module docstring + threat model N17_
- [x] Consent: follow the OB-10 decision (default: send only with analytics consent, since performance beacons are optional processing); SPA checks consent before loading the reporter — _analytics cookie choice; a later choice starts it, withdrawal stops sending_
- [x] Backend maps beacons to `coresync_web_vitals_seconds{metric,route_group}` (LCP, INP, TTFB) and `coresync_web_vitals_cls{route_group}` (CLS is unitless, separate histogram); buckets per metric from the Core Web Vitals thresholds, ≤ 10 each — _seconds 0.1/0.2/0.5/0.8/1.8/2.5/4/8 (all good/poor thresholds), CLS 0.05/0.1/0.15/0.25/0.5; route groups: landing, today, values, goal, report, review, map, community, welcome, settings, info, admin (a test keeps backend and SPA lists equal)_
- [x] Threat-model line for the endpoint (`docs/security/threat-model.md`) and ZAP baseline run against it — _N17; ZAP API scan: no High/Medium on the endpoint, the Low content-type finding fixed (`docs/security/zap-triage.md`)_
- [x] Series ≤ 500 (≤ 4 × 12 × 10 buckets) — _measured 493 with every group × metric hit (492 histogram + 1 rejected reason)_

## Outputs

- Endpoint + SPA reporter + tests (schema, size, rate limit, consent off → no beacon)
- Catalog rows; threat-model line

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| — | | | |

## Summary

Consent-gated, sampled web vitals. The SPA (`src/util/webVitals.js`) loads `web-vitals` only after the analytics cookie choice, maps the path to one of 12 SPA sections and sends LCP/INP/CLS/TTFB once per page view, without credentials. `POST /api/v1/telemetry/vitals` accepts only the closed lists, clamps numbers, refuses anything else with 400 and counts it by reason (schema, size, rate_limited); no cookie, user, IP or path is read, stored or logged. Metrics `coresync_web_vitals_seconds`, `coresync_web_vitals_cls`, `coresync_web_vitals_rejected_total` (docs table regenerated); Frontend health dashboard shows p75 tiles and per-section panels instead of the placeholder. Tests: `test_web_vitals.py` (schema, size, flood, no cookie/IP/DB), cardinality guard + route-group sync test, vitest (consent, sampling, flush once), Playwright `web-vitals.spec.js` (no consent / no choice → no request; consent → 204). Verified on the E2E stack: 493 series worst case, dashboard p75 queries return data through Prometheus. Threat model N17, ZAP run recorded. Commit `[OB-22]`.

## Acceptance criteria

- [x] Unknown metric or route group, oversize body, or a flood from one IP → rejected and counted; no new series appear
- [x] No cookie, user id, IP, URL path or query string reaches a label, log line or the database
- [x] With analytics consent off the SPA sends nothing (Playwright test)
- [x] Frontend health dashboard shows p75 per route group on synthetic traffic
