# I-16.07 · Suggestions for custom values

| Field | Value |
|-------|-------|
| **ID** | I-16.07 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-16.02 |
| **Source** | [`16-ai-coach.md`](../../16-ai-coach.md) §16.1 #2 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Fallback path from the suggestions API to the AI module
- [x] 2. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. New use case `custom_value_ideas` (schema `CustomValueIdeas`: value_ref + 3–5 `DraftGoal`s; template v1 en/ru/es; rules engine: routine / learn / share / milestone ideas for the value, skipping the user's goals and the catalogue ideas already shown).
- `suggestions/controller.custom_value_drafts`: GET goal ideas adds `ai` + `ai_blocked` for a custom value with < 3 catalogue ideas (`AI_FALLBACK_BELOW`), via `ai.access.run` (opt-in, kill switch, AI quota; cache hits free).
- SPA: `getGoalIdeasAPICall` (items + ai + aiBlocked; `getGoalSuggestionsAPICall` unchanged), `useGoalSuggestions` returns `[items, setItems, ai]`, `GoalInspiration` shows AI drafts in `AiResult` (title, range, "First step"), picking fills the editor without template_id. Strings `canvas:suggest.goal.ai_list|starter_action`.
- Tests: `test_ai_custom_value_ideas.py` (7), `goalInspiration.test.js` (+2), mocks in onboarding/goalInspiration tests moved to `getGoalIdeasAPICall`. Not done: `ai_blocked` hint in the UI (e.g. "turn on AI suggestions") — the panel just shows catalogue ideas.

## Value

Values the catalogue doesn't cover still get goal and action ideas.

## Acceptance criteria

- [x] Custom value returns ≥ 3 drafts

