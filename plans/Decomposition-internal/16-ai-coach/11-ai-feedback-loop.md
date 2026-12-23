# I-16.11 · Production feedback loop (thumbs, acceptance)

| Field | Value |
|-------|-------|
| **ID** | I-16.11 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-16.06, I-14.03 |
| **Source** | [`16-ai-coach.md`](../../16-ai-coach.md) §16.3 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Thumbs up/down + accept/dismiss events per use case
- [x] 2. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. Events (events.json, both copies, from I-16.06): `ai_draft_shown|accepted{edited}|dismissed|rated{rating}` with `use_case`. SPA: `components/ai/AiFeedback.js` thumbs inside `AiResult` for every draft with a known `use_case`; `useAiShown(result, useCase)` in GoalSharpen, ExplainValue, WeeklyAiSummary, GoalInspiration (when open); custom-value drafts picked in "Need inspiration?" are reported as accepted on Save (`suggestion.ai`, GoalEditor `aiDraft.useCase`).
- Backend: `metrics_daily.ai` (`analytics/metrics._ai`, 7-day window, all events incl. anonymous) with per-use-case counts and `acceptance_rate_7d` / `helpful_rate_7d`; dashboard columns `ai_shown_7d`, `ai_acceptance_rate_7d`, `ai_acceptance_goal_sharpening_7d`, `ai_acceptance_custom_value_ideas_7d`, `ai_helpful_rate_7d`; AdminKpis chart "AI drafts (7 days)".
- Tests: `test_ai_feedback_metrics.py` (3), `aiFeedback.test.js` (2), additions in adminKpis / goalInspiration / explainValue tests.

## Value

Learn which suggestions help.

## Acceptance criteria

- [x] Acceptance rate visible on the admin dashboard

