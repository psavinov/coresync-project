# I-03.17 · Content waves 2–3 and ranking tuning

| Field | Value |
|-------|-------|
| **ID** | I-03.17 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | ongoing |
| **Depends on** | I-03.16 |
| **Source** | [`03-suggestions-engine.md`](../../03-suggestions-engine.md) §3.4 step 5 |
| **Owner** | — |
| **Last updated** | (done; popularity weights wait for real data) |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Wave 2: remaining values with 5 goals × 3 actions
- [x] 2. Wave 3: complete to 10 × 5
- [x] 3. Tune ranking weights (embedding scoring tuned on the eval; popularity weights unchanged, no acceptance data yet — report script added)
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done.** Waves 2 and 3 went straight to 10 goals × 5 actions for the 80 remaining values (AI-drafted EN/RU/ES with owner consent; header line 2 of each file says so). Catalogue now: 120 values, 1200 goals, 6000 actions; every goal covers min/mid/max. Health content points to a doctor/counsellor; money content gives no investment advice and points to a licensed adviser or free service. Commits per category: finance, health, spirit, fun, relationships, career, community, growth (4 parts).
- Test: `test_suggestion_content.py::test_every_value_has_ten_goals_with_five_actions_covering_all_levels` + full-catalogue validation in every language.
- **Embeddings re-eval (I-03.18 follow-up):** with every value carrying ~30 goal titles, a plain max over goal-title vectors let one specific goal title outrank the value (top-1 70 → 60 %, top-3 85 → 77 %). Now `embedding.vectors` (own text) and `embedding.goal_vectors` are stored apart and scored as `0.75 × best own cosine + 0.25 × mean of top-3 goal cosines` (`GOAL_WEIGHT`, `GOAL_TOP`). Eval on the 99-title sample: **top-1 73 %, top-3 84 %** (keywords 53 / 63 %); stable for w = 0.15–0.3. Worker image rebuilt; vectors refreshed on compose.
- **Popularity weights not tuned:** compose has 0 suggestion events, and there are no real users yet. `PRIOR_WEIGHT` = 20 and `DEFAULT_PRIOR` = 0.1 stay. Tooling for when data exists: `events.acceptance_report()` + `backend/scripts/suggestion_acceptance_report.py` (read-only; `ready_to_tune` once ≥ 30 templates were each shown to ≥ 20 distinct users). Revisit after launch.
- Compose: content imported (`docs/local-development.md` → copy `content/suggestions` into the api container, run the importer with `SUGGESTIONS_CONTENT_DIR`; the image does not ship `content/`).

## Value

Every remaining value gets suggestions, and ranking is tuned from real acceptance data.

## Acceptance criteria

- [x] All ~120 values have suggestions in 3 languages

