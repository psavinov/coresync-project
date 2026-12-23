# I-16.13 · Best-time reminders: learn when actions really get done and draft a better time or weekday

| Field | Value |
|-------|-------|
| **ID** | I-16.13 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 2 d |
| **Depends on** | I-08.11, I-02.02, I-16.04, I-16.05 |
| **Source** | [`16-ai-coach-v2.md`](../../16-ai-coach-v2.md) §3 #2, §4.2 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `ai/timing.py` (pure functions): per action, local completion times of same-day "done" check-ins (`updated_at` in the user's timezone), median and IQR; weekday hint from the rhythm's weakest/best weekday; thresholds in the module
- [x] 2. New use case `reschedule` (schema: action_ref, kind `time|weekday`, text, to_time, to_weekday); `rules` engine + en/ru/es templates; context gains per-action timing (no raw timestamps)
- [x] 3. Endpoint `GET /users/<id>/ai/reschedule` (top ≤ 2 drafts) via `ai.access.run`; SPA card on Today: "Move to 19:30" sends `PATCH` with If-Match (`guarded_update`, which updates `reminder_schedule`); weekday = advice + link
- [x] 4. Weekly summary: `suggest_reschedule` names the concrete time or weekday when a draft exists (template v2)
- [x] 5. Tests + eval cases (synthetic check-in histories with known best times), events `ai_draft_*` with use case `reschedule`, docs
- [x] 6. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Filed from the AI v2 proposal.
- Done. Author decisions: Advanced and Premium (plan feature `ai.coaching`, migration 0067 re-seeds roles);
  rollout flag `ai_coaching` (on, same migration); coaching drafts need the AI opt-in but don't use the daily quota.
- Backend: `ai/timing.py` (moved out of `report/`: its thresholds aren't score rules and `test_report_rules` forbids
  literals there; 00:00 counts as "no time set"), context `timing` for `reschedule` + `weekly_summary` (12 weeks of
  logs, stored profile timezone via `reminder_schedule.user_timezone`), schema `Reschedule`, rules `_reschedule`,
  templates `reschedule.v1`, `weekly_summary.v2` (`suggest_reschedule_time`). Endpoints in `ai/controller.py`:
  `GET …/ai/reschedule` (adds `actions` {version, start/end, goal_id, summary}) and `PUT|DELETE
  …/ai/drafts/<use_case>/<action_id>/dismiss` (28 days, `insight_dismissals` code `AI_RESCHEDULE`).
- Changed from the plan: a **weekday** draft is advice with a "Change the day" link to the goal, not one tap: moving a
  weekly action's `start_date` rewrites its past occurrences. Applying a time keeps start/end dates and the length.
- Evals: `reschedule` × 3 languages (synthetic `timing` from its own RNG so older cases are unchanged), rubric checks
  `to_time`/`to_weekday` against `timing`; baseline updated (1.0). Metrics/events lists gained `reschedule`.
- SPA: `components/ai/TodayCoach.js` (Coach card under the focus strip; `movedTimes`, `useCoachingAvailable`), strings
  `canvas:coach.*`, `errors:plan.features.ai_coaching`, flag key `FLAGS.AI_COACHING`.
- Tests: `test_ai_reschedule.py` (10), `todayCoach.test.js` (5), evals. Test data: `scripts/seed_coaching_demo.py`.
  Test plans TOD-019…023, PLN-019; spec `testplans/specs/tests/05-16-coach.spec.mjs`.

## Value

The generic "try a time that suits you better" becomes a concrete, evidence-backed one-tap change. Reminders that
fire when people actually act get acted on; this targets follow-through directly.

## Design notes

* A **time** draft needs: action has a time of day (`start_date`) and `notify`; ≥ 6 same-day done check-ins in the
  last 8 weeks; |median − scheduled| ≥ 45 min; IQR ≤ 2 h. Round to 15 min.
* A **weekday** draft (weekly / bi-weekly actions) needs ≥ 4 occurrences on the scheduled weekday with a done rate
  ≥ 30 points below the best weekday's shrunk rate, and that weekday has ≥ 3 observations.
* Bias: bell "Done" right after a reminder records the reminder time, not the true time; check-ins created more
  than 12 h after the occurrence day ends are excluded (late logging). Document the bias in the evidence text
  ("you usually check in around…").
* Dismissing a draft snoozes that action's draft for 4 weeks (reuse `insight_dismissals`).
* Pure Python; no new dependencies. Deterministic, so evals are exact.

## Acceptance criteria

- [x] On synthetic histories the drafted time is within 15 min of the generating distribution's median; no draft below the thresholds
- [x] Accepting a draft changes only the time/weekday of that action (If-Match honoured; 412 shows the usual conflict message)
- [x] Context and cache contain no raw timestamps, only the aggregates
