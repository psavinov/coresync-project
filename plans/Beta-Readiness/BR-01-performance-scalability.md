# BR-01 · Performance and scalability

| Field | Value |
|-------|-------|
| **ID** | BR-01 |
| **Type** | Readiness |
| **Status** | 🟨 In progress |
| **Phase** | P1 · Code readiness |
| **Estimate** | 1 d |
| **Depends on** | — |
| **Related tasks** | SR-03, CS-01 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Beta-Readiness/sync-beta.py`.

- [x] 1. Scope confirmed (what exists today, what's missing)
- [x] 2. Checklist walked (every item ticked or N/A with a reason)
- [ ] 3. Gaps filed as `Items/BI-NNN-*.md` and listed below
- [ ] 4. All Blocker and Must items closed (or accepted with a reason)
- [ ] 5. Summary and outputs saved, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- k6 rerun with 150 seeded users at 200 req/s: every flow within the p95 budget, 0 % failed (row in docs/performance-baseline.md); p99 higher than (canvas 344 ms), measured with other work running: rerun on a quiet machine. Remaining: query explain review rerun, Lighthouse on the current build.

## Objective

Hot paths stay fast with real data volumes and the beta cohort online at once.

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [ ] Mongo query patterns vs indexes: `explain()` on the top 20 queries; no collection scans on user-facing routes
- [ ] N+1 patterns (loops issuing queries per item) in lists, reports, social feeds, notifications
- [ ] Payload sizes and pagination on list endpoints; no unbounded responses
- [x] SPA: bundle size per route, code splitting, lazy loading of heavy views (report, map, editor), image sizes — _routes are lazy (`App.js`), postbuild budgets for CSS, fonts and initial JS fail the build (I-04.26, `make budget`)_
- [ ] Core Web Vitals / Lighthouse budgets on landing, today, values, report (mobile profile, slow 4G)
- [x] SSE: connections per worker, memory per connection, behaviour at 10× cohort (B-012 lessons) — _I-08.20: 10k streams on one gevent worker, p95 3 ms (`scripts/load/run_sse_load.sh`, `docs/performance-baseline.md`)_
- [x] Caching: what can be cached (static assets, immutable hashes, read-mostly endpoints) and isn't — _hashed `/assets/*` served `public, max-age=31536000, immutable`, `index.html` and the SW `no-cache` (`frontend/coresync/nginx/default.conf`); the SW caches the shell and Today's reads; ETags on lists (I-15.06); flags/entitlements cached by version_
- [ ] Background jobs: runtime on a realistic dataset; no job holding locks for long
- [ ] Seed a realistic dataset (cohort size × months of use) for all of the above

## Outputs

- Perf baseline table (endpoint p50/p95, bundle sizes, LCP/INP/CLS)

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| — | | | |

## Summary

_Written at step 5._

## Acceptance criteria

- [ ] Every gap is a BI item with a priority
- [ ] No open Blocker items from this task
