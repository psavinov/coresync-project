# I-14.04 · Instrument key server-side events

| Field | Value |
|-------|-------|
| **ID** | I-14.04 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-14.02 |
| **Source** | [`14-analytics-flags-feedback.md`](../../14-analytics-flags-feedback.md) §14.2 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Track sign-up, value/goal/action created, check-in, report generated, invite sent/accepted, subscription changes (when they exist)
- [x] 2. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done: `track()` calls in sign-up (`user_signed_up` password), login password/Google/Facebook (`user_logged_in`), `/auth/verify-email` (`email_verified`), value/goal/action create (`value_created` with `from_template = not custom`, `goal_created`, `action_created` with repeat rule normalised `bi-weekly`→`biweekly`), goal PATCH false→true (`goal_achieved`, once), GET report (`report_generated`, trigger `manual`, `insights` = number of flagged lists/booleans).
- Pending until the features exist (a test lists them, so a new schema event can't be forgotten): `check_in_recorded` (I-02.02), `invite_sent`/`invite_accepted` (I-06.12), `subscription_*` (plan 10). `goal_created.from_template` is always false until plan 3 templates.
- Because `track()` is strict in tests, every existing endpoint test now also checks the props against the schema.

## Value

The metrics that matter (activation, follow-through, conversion) have data from day one of the beta.

## Acceptance criteria

- [x] Each event covered by a test (`backend/test/test_server_events.py`)

