# I-16.06 · Goal sharpening ("Improve" button)

| Field | Value |
|-------|-------|
| **ID** | I-16.06 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 1.5 d |
| **Depends on** | I-16.02, I-16.05 |
| **Source** | [`16-ai-coach.md`](../../16-ai-coach.md) §16.1 #1 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Button in goal editor; synchronous call with 10 s timeout and fallback to catalogue suggestions
- [x] 2. Accept/edit/dismiss draft; events
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `POST /api/v1/users/<id>/ai/goal-sharpening` `{title, value_id, lang?}` (`ai/controller.sharpen_goal`): catalogue material from `ai.catalogue.for_goal_sharpening`, `access.run`; AIUnavailable (incl. timeout) → 200 `{kind: "fallback", items}` (top 5 `personal.goal_suggestions`). Provider timeout enforced in `service.call_with_timeout` (daemon thread; `INTERACTIVE_TIMEOUT_SECONDS` 10, `BACKGROUND_TIMEOUT_SECONDS` 60 for the weekly job).
- SPA: `canvas/GoalSharpen.js` under the goal title (new goals, `useAiAvailable`): draft in `AiResult` (levels, starter actions, note), "Use this draft" fills the form, "Dismiss"; fallback ideas fill via `applySuggestion`; LIMIT_REACHED → UpgradePrompt. Events (new in events.json, both copies): `ai_draft_shown`, `ai_draft_accepted {use_case, edited}` (on Save), `ai_draft_dismissed`; `ai_draft_rated` added for I-16.11.
- Tests: `test_ai_goal_sharpening.py` (5: no documents created, timeout fallback < 2 s + refund, gates, resources), `goalSharpen.test.js` (5).

## Value

Turns "get healthier" into a measurable goal with minimum/target/stretch and 3 starter actions, as an editable draft.

## Acceptance criteria

- [x] Nothing created without user confirmation

