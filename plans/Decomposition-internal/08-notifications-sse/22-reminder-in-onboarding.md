# I-08.22 · Ask for a reminder at the end of setup

| Field | Value |
|-------|-------|
| **ID** | I-08.22 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-08.21, I-04.17 |
| **Source** | Project review (top 10 proposals) |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Last onboarding step: "Email me my day at HH:MM" or "Not now" (nothing preselected)
- [x] 2. Yes saves the morning summary time and reminder emails
- [x] 3. Tests, E2E, test plans, docs
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Filed from the project review.
- Done. ReminderChoice in OnboardingWizard saves morning_summary + reminder.due email=instant; onboarding_completed has reminder=email|none|unanswered. Unanswered = Not now.

## Value

A new user who doesn't open the app hears nothing: every suggested action has reminders off and reminder emails are off.

## Acceptance criteria

- [x] Choosing Yes sends one email on a day with due actions
- [x] Not now changes no preference
