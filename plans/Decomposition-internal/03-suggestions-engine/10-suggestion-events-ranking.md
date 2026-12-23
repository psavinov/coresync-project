# I-03.10 · Suggestion events and ranking v1

| Field | Value |
|-------|-------|
| **ID** | I-03.10 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-03.08 |
| **Source** | [`03-suggestions-engine.md`](../../03-suggestions-engine.md) §3.3, §3.5 Ranking |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `suggestion_events` collection (TTL 180 d) + `POST /users/{id}/suggestions/events` batch
- [x] 2. Ranking: unused → level/horizon match → Bayesian-smoothed acceptance → editorial order
- [x] 3. Nightly popularity update job (or on-demand until jobs exist)
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done: `suggestion_events` (TTL 180 d on `at`, migration 0029, erased with the account) + `POST /users/{id}/suggestions/events` (`{events: [{kind: value|goal|action, template_id, event: shown|accepted|dismissed, lang}]}`, ≤ 100 per batch, 60/min per IP, unknown template ids skipped → `{recorded, ignored}`); `suggestions/events.py`. Ranking (`suggestions/ranking.py`): not dismissed by this user → match (requested level / `horizon` query param, then linked-vs-mapped or source-goal order) → `popularity` → editorial `order` (importer now stores the position in the content tree) → id. Nightly `jobs/suggestions.update_suggestion_popularity` (03:45): distinct-user counts per template, Bayesian smoothing `(accepted + 20·prior)/(shown + 20)` with the per-kind prior; writes `acceptance {shown, accepted, dismissed, score}` + `popularity = round(score·1000)`, moves `updated_at` only when popularity changes (cache + values ETag reload). `acceptance` is importer-managed (re-imports keep it). Tests: `test_suggestion_ranking.py`. FE does not send events yet: wire in I-03.12/13.

## Value

The catalogue learns which ideas people actually accept, so better suggestions rise to the top.

## Acceptance criteria

- [x] Ranking order deterministic for fixtures

