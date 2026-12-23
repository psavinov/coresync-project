# B-054 · Setup wizard: "Choose your first steps" is always empty on the Free plan

| Field | Value |
|-------|-------|
| **ID** | B-054 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S2 Major |
| **Area** | Frontend · setup wizard (`canvas/OnboardingWizard.js`); Backend · action suggestions (plan gate) |
| **Found in** | /app/welcome › step 5 (testplans 04-onboarding ONB-007) |
| **Related tasks** | I-04.17, I-03.15 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Found by the automated test-plan run (Playwright against the `coresync-e2e` stack).
- Fixed (ef28e75). `GET …/suggestions/actions` keeps `suggestions.actions` (paid) but `requires_feature(…, unless=_wizard_goal)` lets it through while the user's onboarding is `in_progress` and `goal_id` is one of the wizard's own `goal_ids`; finishing or skipping ends the exception. The wizard asks with `useActionSuggestions(id, {wizard: true})`. Tests: `test_setup_wizard_gets_action_ideas_on_free` (test_rbac_wiring.py), onboarding.test.js [B-054]. E2E: ONB-006..008/010 on a Free persona ends with actions on Today.

## Description

Every new account starts on Free, and for Free the wizard's last step never offers actions: each goal shows "No ready-made actions for this goal yet. Add your own from the goal page." The same goals on Advanced get 3 ticked/unticked suggestions each.

## Steps to reproduce

1. Sign up a new account (Free) and start the wizard.
2. Pick Health, Family, Knowledge; keep the suggested goals (e.g. "Walk more every day", "Have a weekly family dinner").
3. Go to "Choose your first steps".

## Expected

Suggested actions as checkboxes (first one ticked), as for ONB-007: "Tick two suggested actions… the picked actions are there" on Today.

## Actual

No checkboxes; "No ready-made actions for this goal yet." for every goal. No `/suggestions/actions` request is made for Free. With an Advanced account the same step shows e.g. "Take a 10-minute walk" ✓, "Take the stairs instead of the lift", "Take a 30-minute walk".

## Analysis

Action suggestions are an Advanced feature (`suggestions.actions`), and the wizard uses the same gated hook (`useActionSuggestions`). The first-run wizard should be exempt (or use a small free allowance), otherwise the core onboarding promise (first steps on Today) is broken for every new user.

## Acceptance criteria

- [x] A new Free account sees suggested first steps for catalogue goals in the wizard
- [x] Ticked steps are created and appear on Today
- [x] E2E: wizard on a Free account ends with ≥ 1 action on Today
