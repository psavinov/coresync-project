# I-16.08 · Report explanations in plain language

| Field | Value |
|-------|-------|
| **ID** | I-16.08 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-16.02 |
| **Source** | [`16-ai-coach.md`](../../16-ai-coach.md) §16.1 #4 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. "Explain" action on value cards using insight codes + metrics
- [x] 2. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `backend/src/ai/controller.py` (blueprint `ai`, registered in app_factory): `POST /api/v1/users/<id>/ai/report-explanation` `{value_id, lang?}` (Pydantic `ExplainRequest`) → 404 for another user's/unknown value → `access.run("report_explanation")`; `respond()` maps Blocked / AIUnavailable (503 `AI_UNAVAILABLE`); `@api_doc(errors=ERRORS)` lists the AI codes; rate limit 30/min.
- SPA: `util/api/ai.api.js` (typed, `make api-types` run), `components/ai/useAiAvailable.js` (opted in + kill switch off + quota ≠ 0), `report/ExplainValue.js` under each value card's text: draft in `AiResult` (label, text, facts), hide; LIMIT_REACHED → UpgradePrompt, other errors → alert. Strings `report:explain.*`, `errors:AI_UNAVAILABLE`.
- Tests: `test_ai_report_explanation.py` (5: every number in the text is one of the user's own context numbers, another user's titles never appear; language; gates; free/unavailable; OpenAPI codes), `explainValue.test.js` (4). Fixed a config leak in `test_ai_module.py` (ai_provider set without monkeypatch). API CHANGELOG Unreleased updated.

## Value

"Why is Health 'needs attention'?" answered with the user's own numbers.

## Acceptance criteria

- [x] Explanation references only the user's data

