# B-073 · AI suggestions: the daily limit is shown only on Free (0), not on paid plans

| Field | Value |
|-------|-------|
| **ID** | B-073 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S4 Trivial |
| **Area** | Frontend · `components/ai/AiSettings.js` |
| **Found in** | /settings/social (SOC-026) |
| **Related tasks** | I-16.05 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Found by the automated test-plan run (Playwright against the `coresync-e2e` stack).
- Fixed. AiSettings: when `ai.requests_per_day` is a positive number, a muted line 'Up to N AI drafts per day on your plan.' (plural forms en/ru/es); 0 keeps the UpgradePrompt; unknown/unlimited shows nothing. Tests: aiSettings.test.js [B-073]; testplan SOC-026 asserts the exact line on Advanced and passes.


## Description

On Free the note says "AI drafts per day: up to 0 on your plan. Advanced: up to 3." On Advanced, after turning on "Get AI suggestions" ("Saved."), no daily limit is shown anywhere.

## Steps to reproduce

1. Advanced account › Settings › Social & privacy.
2. Turn on "Get AI suggestions".

## Expected

"Saved." and the help text shows the daily AI limit (3 for Advanced) (SOC-026).

## Actual

"Saved." only; `AiSettings.js` renders the limit only when `perDay === 0` (as an `UpgradePrompt`).

## Analysis

When `perDay > 0`, show a plain line such as "Up to 3 AI drafts per day on your plan."

## Acceptance criteria

- [x] Advanced shows "up to 3"
- [x] Free note unchanged
