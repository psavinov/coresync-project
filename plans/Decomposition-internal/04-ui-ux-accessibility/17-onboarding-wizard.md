# I-04.17 · Onboarding wizard (first login)

| Field | Value |
|-------|-------|
| **ID** | I-04.17 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 2.5 d |
| **Depends on** | I-04.15, I-03.11, I-03.12, I-03.13 |
| **Source** | [`04-ui-ux-accessibility.md`](../../04-ui-ux-accessibility.md) §4.3 #6, 03 §3.6 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Steps: 30 s intro → pick 3–5 values → rate importance → pick a goal per value → accept suggested actions → Today
- [x] 2. Skippable and resumable (progress stored on the user)
- [x] 3. Accessible stepper, localized
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Steps 1–3 done. `src/canvas/OnboardingWizard.js` at `/app/welcome` (route in `App.js`, title `page_title.welcome`, `welcome` prop through `CanvasRoute` → `MyCoreSync`). Steps: intro → pick 3–5 values (`ValueCatalogue` now takes `selectedKeys`) → importance sliders → one goal per value (≤ 5 ideas from I-03.08, "My own goal" or "Not now") → suggested actions (≤ 3 per goal, minimum level first, first one ticked; created with `POST /actions/batch`) → Today with a success toast. Each step creates its items at once and stores `{status, step, value_ids, goal_ids}` via the new `PUT /users/{id}/onboarding` (returned as `onboarding` on every user JSON), so reload resumes; "Skip setup" on every step. `needsOnboarding()`: opens instead of Today for `onboarding === null` with no values, or `status: in_progress` (a profile cached before the field existed — `undefined` — is left alone). Stepper is an `<ol aria-label>` with `aria-current="step"`; focus moves to each step's h2; strings in `canvas:onboarding.*` (RU/ES drafts). Analytics `onboarding_step_viewed` / `onboarding_completed`. E2E: `createUser()` now marks the wizard skipped (pass `onboarding: null` to meet it); `signup.spec` skips it; new `e2e/tests/onboarding.spec.js` walks it with a reload and two axe scans (all 14 E2E pass). Without I-03.15 content the goal step offers only own/none and the action step says there are no ready-made actions. **Open (step 4):** the "< 3 minutes" usability test with a real person; by-eye check at 320–375 px. No celebration animation beyond the toast (CSS budget 34.3/35 KB).
- (batch 9): owner signed off the wizard usability run (< 3 minutes criterion). Closed.

## Value

New users reach a meaningful setup in under 3 minutes: values → importance → goals → actions → Today with a celebration.

## Acceptance criteria

- [x] New user can finish in < 3 minutes in a usability test
- [x] Resume after reload works

