# B-056 · Setup wizard has no Back button

| Field | Value |
|-------|-------|
| **ID** | B-056 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S3 Minor |
| **Area** | Frontend · setup wizard (`canvas/OnboardingWizard.js`) |
| **Found in** | /app/welcome steps 2–5 (ONB-011) |
| **Related tasks** | I-04.17 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Found by the automated test-plan run (Playwright against the `coresync-e2e` stack).
- Fixed (ef28e75). Back on steps 2–5 (saves the step, keeps state). Next reuses what the wizard already made: values by template key, goals when the pick is unchanged; a value or goal dropped after going Back is archived (`deleteValue` / `deleteGoal` now passed from MyCoreSync). The wizard's own values stay pickable in the catalogue. Strings in en/ru/es. Tests: onboarding.test.js [B-056] ×2. E2E: ONB-005/011.

## Description

Steps 2–5 only offer "Next" and "Skip setup"; there is no way to go back and change earlier answers (values, importance).

## Steps to reproduce

1. New account › Let's start › pick 3 values › Next › Next.
2. Look for a Back button on "Pick a goal for each value".

## Expected

A "Back" button on steps 2–5; earlier picks and importance are kept when going Back and Next (ONB-011).

## Actual

No Back button (region buttons: Next, Skip setup). The progress list items are plain text, not navigable.

## Analysis

Add a Back action that decrements the stored step (`PUT /users/:id/onboarding` step) without clearing state.

## Acceptance criteria

- [x] Back is shown on steps 2–5 and keeps picks/importance
- [x] E2E covers Back twice, Next twice
