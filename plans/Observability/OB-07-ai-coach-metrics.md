# OB-07 · AI coach metrics (usage, fallbacks, latency, tokens, cost)

| Field | Value |
|-------|-------|
| **ID** | OB-07 |
| **Type** | Observability task |
| **Status** | ✅ Done |
| **Phase** | P1 · Technical metrics |
| **Estimate** | 0.5 d |
| **Depends on** | OB-02 |
| **Related tasks** | BR-13, BR-18, SR-11, plan 16 |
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

- Code, tests and docs are committed (`[OB-07]`). Open: step 4, the live check. Docker VM disk full (58 GB, 0 free), so the monitoring stack couldn't start; `docker volume prune` freed 5 kB (the other 236 unused volumes are named). Next: free ~5 GB (`docker volume prune -a` / `docker image prune -a` need the owner's OK), then `docker compose --profile monitoring up -d`, run `scripts/load/run_k6.sh`, tick the pending boxes.

## Objective

Know whether the AI coach works, falls back, and what it costs, before cost caps matter (BR-13).

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] Verified: only the `rules` provider is registered (`ai/adapter.py` registry); `provider` label values come from `adapter.names()`, so an LLM adapter added by plan 16 extends the set without a code change here. Tokens/cost stay zero until then; build the metrics now so BR-13 caps have data on day one
- [x] In `ai/service.py`: `coresync_ai_requests_total{use_case,provider,outcome}` (ok, cache_hit, fallback, invalid_output, timeout, moderated, quota) at the single exit point of `generate`
- [x] `coresync_ai_provider_duration_seconds{provider}` around `call_with_timeout`; buckets include the 10 s interactive timeout
- [x] Tokens and cost: `coresync_ai_tokens_total{provider,direction}` and `coresync_ai_cost_usd_total{provider}` from the provider adapter's usage data (zero for the `rules` provider); price table in settings, not code
- [x] Per-user quota hits counted without user labels; budget cap gauge `coresync_ai_budget_remaining_ratio` when BR-13 defines the cap (optional) — _quota hits are counted in `ai.access.run`; the optional budget gauge waits for BR-13_
- [x] Never label by prompt, template text, language or user; `template_version` stays out of labels (use `coresync_ai_template_info` only if needed)
- [x] Acceptance/helpful rates stay in `metrics_daily` (OB-12 mirrors them); don't duplicate in app counters

## Outputs

- AI metrics + tests with the fake provider
- Cost-per-day query documented for the dashboard

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| — | | | |

## Summary

`ai.service.generate` counts every call once in `ai_requests_total{use_case,provider,outcome}` (ok, cache_hit, fallback, invalid_output, timeout, moderated; quota in `ai.access.run`); provider latency histogram around the provider call; `record_usage` turns a provider's `last_usage` into tokens and cost (price table `ai_price_per_mtok` in settings; zero for `rules`). `ProviderTimeout` (subclass of `ProviderUnavailable`) tells timeouts from outages. No prompt, output or user reaches a label or log line. Cost-per-day query for the dashboard: `sum(increase(coresync_ai_cost_usd_total[1d]))`.

## Acceptance criteria

- [x] Provider failure → `fallback` outcome and no 5xx in a test
- [x] Series ≤ 150
- [x] No prompt or output text reaches a label or log line
