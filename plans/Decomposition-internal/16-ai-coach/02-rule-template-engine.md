# I-16.02 · Rule/template engine back-end (default, no model)

| Field | Value |
|-------|-------|
| **ID** | I-16.02 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-16.01, I-02.07 |
| **Source** | [`16-ai-coach.md`](../../16-ai-coach.md) §16.3 back-end 1 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Implement adapter for use cases 1, 3, 4 (basic level) using templates per language
- [x] 2. Tests per use case
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `backend/src/ai/rules.py`: `RulesProvider` (registered as `rules`, the default): goal_sharpening (closest catalogue goal by stemmed word overlap → its levels + ≤3 actions; else generic weekly-frequency levels + 2 starter actions), weekly_summary (achieved goal / best value → went well; most-missed action → slipped + reschedule tip; else top insight tip / keep going; empty-week case), report_explanation (status sentence with importance/effort %, facts: weight, 4-week check-ins, goal count, top insight on the value or its goals). Strings per language from the v1 templates. `ai/catalogue.py`: catalogue material for goal sharpening (plan 3 matching).
- Tests `test_ai_rules.py` (13): each use case, en/ru/es, same input → same output (5 runs, validated), bad input → AIUnavailable. Docs section in `docs/ai/README.md`.

## Value

Free, private, deterministic coaching from report insight codes, check-in stats and the suggestion catalogue.

## Acceptance criteria

- [x] Same input → same output

