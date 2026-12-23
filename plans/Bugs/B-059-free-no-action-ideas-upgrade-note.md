# B-059 · Free goal page: no "Action ideas: available on Advanced." note

| Field | Value |
|-------|-------|
| **ID** | B-059 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S3 Minor |
| **Area** | Frontend · goal page (`canvas/GoalDetail.js`) |
| **Found in** | /app/goals/:id as Free (ACT-020, PLN-002) |
| **Related tasks** | I-10.x, I-03.15 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Found by the automated test-plan run (Playwright against the `coresync-e2e` stack).
- Fixed (ef28e75). The goal page shows one `UpgradePrompt feature="suggestions.actions"` under the targets ladder when the plan lacks action ideas: “Action ideas: available on Advanced. See what each plan includes” (new tab). Tests: actionSuggestions.test.js [B-059]. E2E: ACT-020.

## Description

On Free the suggested-actions button is simply absent. The plan-limit rule says a locked feature must explain itself with "<Feature>: available on Advanced." and a "See what each plan includes" link.

## Steps to reproduce

1. Log in as Free with a goal from a catalogue value.
2. Open the goal page.

## Expected

"Action ideas: available on Advanced." with a link to the plans (as Report shows "Comparing reports: available on Advanced.").

## Actual

No note at all; on Advanced the page shows "Suggested actions (5)" per level. The `available_on` sentence (`util/api/errorMessages.js`) is only shown after an API error.

## Analysis

Render the same upgrade note component the report uses for compare when the entitlement `suggestions.actions` is off.

## Acceptance criteria

- [x] Free goal page shows the note with the plans link (new tab)
- [x] Advanced/Premium don't see it
