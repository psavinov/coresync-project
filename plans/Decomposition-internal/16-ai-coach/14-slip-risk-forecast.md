# I-16.14 · Slip-risk forecast: actions likely to be missed this week, with one-tap remedies

| Field | Value |
|-------|-------|
| **ID** | I-16.14 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 2 d |
| **Depends on** | I-02.07, I-16.13 |
| **Source** | [`16-ai-coach-v2.md`](../../16-ai-coach-v2.md) §3 #3, §4.3 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `ai/risk.py` (pure): per action P(done next occurrence) = Beta posterior over past occurrences with exponential decay (half-life 28 days after the back-test), prior from global per-`repeat_rule` rates (strength 2); weekday factor tried and dropped
- [x] 2. Global priors job (weekly, aggregate counts only, no user ids) stored in `ai_priors`; defaults shipped in code for an empty database
- [x] 3. Back-test `ai/evals/slip_risk_backtest.py` on synthetic histories: Brier score and calibration table vs the "last 4 weeks rate" baseline; numbers in the resume notes
- [x] 4. Use case `slip_risk` (p < 0.4, ≥ 3 past occurrences, due within 7 days) with one remedy: better time (I-16.13, one tap), pause with the what-if score (opens the goal), or a smaller version; en/ru/es
- [x] 5. Today card "At risk this week" (≤ 2 actions, dismissible), weekly summary suggests keeping an eye on it when nothing slipped; events and docs
- [x] 6. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Filed from the AI v2 proposal.
- Done. Changed from the plan: a coaching use case `slip_risk` (same gates as I-16.13: `ai.coaching`,
  `ai_coaching` flag, opt-in, no quota) instead of a report insight code, so it stays an opt-in AI draft; remedies
  `pause`/`smaller` open the goal (the app has no pause, like the report's best moves) instead of changing the action;
  the weekly summary uses it as a suggestion ("Keep an eye on …") when nothing slipped, not as `slipped`.
- Back-test (`python -m ai.evals.slip_risk_backtest`, synthetic, 200 users, 28 evaluation days): Brier 0.1778 vs
  baseline 0.1806 (seed 7), 0.1814 vs 0.1832 (seed 11); calibration within ±0.01–0.03 in every bucket. A weekday factor
  shrunk toward 1 made it worse at every strength (8/20), so it was dropped; half-life 28 d, prior strength 2 were best.
- `ai_priors` (job `refresh_slip_risk_priors`, Mondays 03:50; classified NOT_USER_DATA; ≥ 50 occurrences per rule).
- Context `risk` (+ what-if pause score), schema `SlipRisk`, rules `_slip_risk`, template `slip_risk.v1`,
  `weekly_summary.v2` `suggest_at_risk`, endpoint `GET …/ai/slip-risk` (shared `_coaching` helper), dismiss code
  `AI_SLIP_RISK`. Evals: `slip_risk` × 3 languages (synthetic `risk`), rubric checks chance and remedy; baseline 1.0.
- SPA: TodayCoach shows "At risk this week" first; an at-risk action isn't repeated as a better time. Tests:
  `test_ai_slip_risk.py` (9), `todayCoach.test.js` (6). Demo scenario `risk`; test plans TOD-024…026; spec TOD-024/025.

## Value

Coaching moves from looking back ("this slipped") to acting before the week is lost, with a concrete, reversible
change and its exact effect on the alignment score.

## Design notes

* Explainable by construction: the card says why ("done 2 of the last 6 times; Mondays are your weakest day").
* No cross-user training: priors are aggregate rates per repeat rule, refreshed weekly; a user's data only shapes
  their own posterior.
* Remedies are drafts (`AiResult`); nothing changes until the user accepts. Pause and "smaller" open the goal (the
  app has no pause state).
* Constants live in `ai/risk.py` (not score rules); the AI cache (24 h, keyed by the whole context) holds results.

## Acceptance criteria

- [x] Back-test: Brier score better than the baseline; predicted 0.2–0.4 bucket observed within ±0.1
- [x] At most 2 at-risk actions shown; none for actions with < 3 past occurrences
- [x] Pause remedy shows the same score change as `whatif.simulate` (test)
