# I-16.09 · Weekly review summary

| Field | Value |
|-------|-------|
| **ID** | I-16.09 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 1.5 d |
| **Depends on** | I-16.02, I-02.21 |
| **Source** | [`16-ai-coach.md`](../../16-ai-coach.md) §16.1 #3 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Background job after the weekly snapshot; in-app (and email when digests exist)
- [x] 2. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `ai/weekly.py`: `create_summary(db, user_id, report_id)` (missing / exists / not_opted_in / not_in_plan / inactive / killed / unavailable, else stores `reports.ai_summary` {kind, label, language, provider, template_version, output, created_at} and notifies `insight.new` `AI_WEEKLY_SUMMARY` for drafts), `latest()` (≤ 8 days). Job `jobs/ai.py` `create_weekly_ai_summary` (registry), enqueued from `report/weekly.create_weekly` with idempotency key `ai-weekly:<report>` for opted-in users. `quota=False` (doesn't use the daily quota). Digest lines en/ru/es. Consent withdrawal unsets stored recaps.
- `GET /api/v1/users/<id>/ai/weekly-summary` → `{summary}` (null unless opted in). SPA: `report/WeeklyAiSummary.js` ("Your week" card under the summary on /app/report, `AiResult`), inbox `insight.new` → sparkles icon, links to /app/report, `common:inbox.codes.ai_weekly_summary`.
- Tests `test_ai_weekly_summary.py` (5), `weeklyAiSummary.test.js` (3). Not done: a dedicated email template (email goes through preferences/digests only; `insight.new` email is off by default).

## Value

A 3–4 sentence weekly recap: what went well, what slipped, one suggestion.

## Acceptance criteria

- [x] Generated for active opted-in users only

