# B-067 · Visual suite: landing baselines not re-recorded after Pricing/About changes (12/12 fail)

| Field | Value |
|-------|-------|
| **ID** | B-067 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S4 Trivial |
| **Area** | Tests · visual (`frontend/coresync/e2e/visual/__screenshots__`) |
| **Found in** | `npm run test:visual` |
| **Related tasks** | B-045, B-046, I-01.20 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Found by the automated test-plan run (Playwright against the `coresync-e2e` stack).
- Fixed. Reviewed the new shots: 12 landing (Pricing, new About, B-065 cookie buttons and footer) and 6 settings at 375 px and es-1280 (the Notifications tab from B-068 wraps the tab row). Then test:visual:update; test:visual 24/24 green.


## Description

`npm run test:visual` fails on every landing screenshot because the page grew (Pricing section, new About) but the baselines date from B-038.

## Steps to reproduce

1. npm run e2e:up && npm run test:visual (frontend/coresync).

## Expected

Green after intentional landing changes (baselines updated with B-045/B-046).

## Actual

12 failed (`landing` in en/ru/es × 375/1280 × light/dark): "Expected an image 375px by 2631px, received 375px by 4683px". The other 12 screens pass.

## Analysis

Review the new landing shots (see B-065 for small footer/banner issues), then `npm run test:visual:update` and commit the PNGs.

## Acceptance criteria

- [x] test:visual passes
- [x] New baselines reviewed in the PR
