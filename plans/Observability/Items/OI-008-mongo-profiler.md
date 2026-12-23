# OI-008 · Mongo profiler stays off: the app-side listener is the slow-operation source

| Field | Value |
|-------|-------|
| **ID** | OI-008 |
| **Type** | Observability item |
| **Status** | ⚪ Deferred |
| **Priority** | Could |
| **Area** | Metrics |
| **Found in** | OB-05 |
| **Related tasks** | OB-05, OB-12 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Deferred (with reason). Tick each step when it's finished and merged locally; then run `python3 plans/Observability/sync-observability.py`.

- [ ] 1. Gap confirmed (evidence: what's missing or failing)
- [ ] 2. Done (code, config, document or decision)
- [ ] 3. Verified on the monitoring stack (test, query or dashboard check)
- [ ] 4. Docs/plans updated, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Gap

`coresync_mongo_slow_commands_total{collection}` counts commands over 100 ms from the driver, but it doesn't say *which query* (no filters are read, on purpose). The Mongo profiler (`db.setProfilingLevel(1, {slowms: 100})`) would, at a cost in `system.profile` writes and a privilege beyond `clusterMonitor`.

## Proposal

If the beta shows a slow collection, enable the profiler on a staging copy and read `system.profile` by hand; `scripts/explain_queries.py` already explains captured queries. Never in production without a review (the profile stores query shapes and values).

## Decision (only for ⚪ Deferred)

The listener answers "is it slow, which collection"; the shape of the query is found with `explain_queries.py` against a copy. Revisit if a production slow-query hunt needs it · accepted by the owner when OB-14 alerts fire for the first time.

## Acceptance criteria

- [ ] Decision recorded
