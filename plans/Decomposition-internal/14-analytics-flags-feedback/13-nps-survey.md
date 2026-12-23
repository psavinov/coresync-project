# I-14.13 · NPS / CSAT micro-survey

| Field | Value |
|-------|-------|
| **ID** | I-14.13 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-14.03 |
| **Source** | [`14-analytics-flags-feedback.md`](../../14-analytics-flags-feedback.md) §14.4 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Trigger after weekly review or 30 days of use; dismissible
- [x] 2. Store responses as events
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done.** Backend `controller/survey_controller.py`: `GET /users/{id}/survey?context=weekly_review|app` → CSAT (1–5, "How useful was this weekly review?") after a finished review, NPS (0–10) in the app once the account is 30 days old; `POST` with `action` shown / answered / dismissed. `shown` atomically takes the quarter (`users.survey.last_prompted_at`, 90 days, shared by both surveys), so it is shown at most once per quarter even with several tabs; an answer or dismissal is accepted once, within 1 day of being shown.
- Responses are stored only as analytics events `survey_answered` {survey, trigger, score} / `survey_dismissed` (added to both `events.json` copies), via `track()` (pseudonymous with consent, unattributed without). `metrics_daily.surveys` sums them per day: NPS promoters/passives/detractors and score, CSAT mean, dismissals.
- Frontend `components/survey/MicroSurvey.js` (one-tap score buttons, "Not now", thanks message; silent on errors), mounted in `CanvasRoute` (context `app`, not on `/app/review`) and on the finished weekly review. EN/RU/ES strings under `common:survey`.
- Tests: `backend/test/test_survey.py`, `frontend/coresync/src/__tests__/survey/MicroSurvey.test.js`; the server-event guard test lists the two new events as instrumented.
- Follow-up for the admin dashboard (I-14.07+): show NPS over 90 days by summing daily counts (not averaging daily scores).

## Value

Measures satisfaction at the right moments without nagging (max once a quarter).

## Acceptance criteria

- [x] Shown at most once per quarter

