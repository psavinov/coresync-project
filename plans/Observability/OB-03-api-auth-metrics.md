# OB-03 · API, rate-limit and authentication metrics

| Field | Value |
|-------|-------|
| **ID** | OB-03 |
| **Type** | Observability task |
| **Status** | ✅ Done |
| **Phase** | P1 · Technical metrics |
| **Estimate** | 1 d |
| **Depends on** | OB-02 |
| **Related tasks** | SR-04, SR-08, SF-033 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Observability/sync-observability.py`.

- [x] 1. Scope confirmed against the code and the Metrics-Catalog (what exists, what's missing)
- [x] 2. Implemented (code/config/dashboards)
- [x] 3. Tests added (unit, cardinality guard, promtool, dashboard lint as relevant)
- [x] 4. Verified on the `monitoring` stack (series count measured, queries return data) — _verified on the live `monitoring` stack (all 12 scrape targets up)_
- [x] 5. Docs and Metrics-Catalog updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Code, tests and docs are committed (`[OB-03]`). Open: step 4, the live check. Docker VM disk full (58 GB, 0 free), so the monitoring stack couldn't start; `docker volume prune` freed 5 kB (the other 236 unused volumes are named). Next: free ~5 GB (`docker volume prune -a` / `docker image prune -a` need the owner's OK), then `docker compose --profile monitoring up -d`, run `scripts/load/run_k6.sh`, tick the pending boxes.

## Objective

See load, errors, saturation and abuse on the API without paying for a status × route × bucket explosion.

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] Retune `coresync_http_request_duration_seconds`: custom buckets (0.01 … 10 s, ≤ 11), `status_class` instead of `status` if OB-01 shows the budget is exceeded; keep exact `status` on `coresync_http_request_total` (alerts depend on it); update the two promtool tests and the dashboard queries accordingly
- [x] Add `coresync_http_requests_in_flight{service}` (gauge, `livesum`) and `coresync_http_exceptions_total{service,exception}` (allowlisted classes + `other`) via an error-handler hook
- [x] Add `coresync_rate_limit_hits_total{limiter}` at the limiter choke point (names from the limiter registry, ≈ 15)
- [x] Add `coresync_auth_attempts_total{method,outcome}` for password, Google, Facebook, passkey, MFA (TOTP/recovery); success and failure, throttled; never the account or IP
- [x] **Rate limiter fail-open:** `util/rate_limit.py` allows every request when Redis is unreachable (only a log warning today). Add `coresync_rate_limiter_fail_open_total{op}` (check, reset) at those three branches, so an abuse window during a Redis outage is visible and alertable (OB-14 `RateLimiterFailOpen`)
- [x] **Refresh-token reuse:** `auth/sessions.py` revokes a session on reuse but only logs a warning; emit it as security event `refresh_token_reused` (same `coresync.security` path, so it lands in `coresync_security_events_total`) — the strongest stolen-token signal we have (OB-14 `RefreshTokenReuse`)
- [x] **Gunicorn saturation:** `coresync_gunicorn_workers{service}` (configured workers × threads, set at start) so `in_flight / workers` is a saturation ratio; `coresync_gunicorn_worker_aborts_total{service}` from the `worker_abort` hook in `gunicorn.conf.py` (worker timeouts kill requests without a 5xx in the Flask metrics)
- [x] Keep `coresync_security_events_total` as the security view; document the difference (security events = alerts, auth attempts = trends)
- [x] Release marker: `coresync_app_info{version}` already exists; verify it is exported by api, events and worker for annotations — _live: exported by api, events and worker_
- [x] Measure the series after the change; must be ≤ 8 000 for api + events combined — _measured in-process: ≈ 5 700 with two status classes, ≈ 8 600 with three; k6 run pending_

## Outputs

- Retuned HTTP metrics; 7 new metrics + 1 new security event; tests; updated alert tests
- Measured series count in the Catalog

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| — | | | |

## Summary

Histogram `coresync_http_request_duration_seconds` now has `status_class` and the route without `/api/v1` (205 instead of 349 route×method series, 11 buckets); the exact status stays on `coresync_http_request_total`. New: in-flight gauge, `http_exceptions_total{exception}` (class name only), `rate_limit_hits_total{limiter}` (67 limiters), `auth_attempts_total{method,outcome}` (counted at the `security_event` choke point; an MFA login counts once, as the MFA step), `rate_limiter_fail_open_total{op}`, security event `refresh_token_reused`, gunicorn workers gauge and worker-abort counter. `/api/v1/events/stream` is now excluded from the request metrics too. The overview dashboard queries use `status_class` / the counter. Facebook and magic-link values are reserved in the enum (no such login exists).

## Acceptance criteria

- [x] Existing alerts keep firing in promtool tests
- [x] A request that raises is counted once in `http_exceptions_total` and once as 5xx
- [x] With Redis stopped, a rate-limited route increments `rate_limiter_fail_open_total{op="check"}`; a replayed refresh token increments `security_events_total{event="refresh_token_reused"}`
- [x] Series for HTTP metrics ≤ budget under the k6 load — _live under k6 (100 req/s): 174 `coresync_http_*` series on api+events (budget ≤ 8 000)_
