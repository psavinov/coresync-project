# I-12.18 · k6 load-test baseline (local)

| Field | Value |
|-------|-------|
| **ID** | I-12.18 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-12.03 |
| **Source** | [`12-platform-operations.md`](../../12-platform-operations.md) §12.8 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. k6 scripts for key flows; budget p95 < 300 ms
- [x] 2. Results recorded per release candidate
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `scripts/load/run_k6.sh` (overlay `scripts/load/docker-compose.k6.yml` on the E2E stack): `seed` service inserts bcrypt users (`scripts/load/k6/seed_users.py`), `grafana/k6:1.8.3` runs `scripts/load/k6/baseline.js` — setup builds 3×2×2 actions + 14 days of check-ins per user via the API; constant-arrival-rate flows canvas 45 % / today 25 % / report 15 % / refresh 12 % / login 3 %; thresholds p95 < 300 ms (login < 800 ms), < 1 % failed. The refresh cookie is `Secure`, so k6 carries it by hand (Go's jar won't send it over http).
- Results (M1 Pro, 2 gunicorn workers × 4 threads): 200 req/s → p95 6–12 ms (login 251 ms), 0 % failed; 400 req/s → p95 ≤ 201 ms but p99 > 1 s; saturates at ~520 req/s. Recorded in `docs/performance-baseline.md` — add a row per release candidate.
- The SSE fan-out flow from §12.8 is covered by I-08.20 (`run_sse_load.sh`).

## Value

Known performance baseline for login/refresh, canvas load and report generation.

## Acceptance criteria

- [x] Baseline numbers documented (`docs/performance-baseline.md`)

