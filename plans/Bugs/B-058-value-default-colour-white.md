# B-058 · New value saved without choosing a colour is white (#ffffff)

| Field | Value |
|-------|-------|
| **ID** | B-058 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S3 Minor |
| **Area** | Frontend · value editor (`canvas/ValueEditor.js`) |
| **Found in** | /app/values › Add a value (VAL-003, VAL-006) |
| **Related tasks** | I-09.16 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Found by the automated test-plan run (Playwright against the `coresync-e2e` stack).
- Fixed (ef28e75). A new value starts on the first palette colour (Coral) with the custom panel closed; picking a catalogue value switches to its `suggested_color` until the user chooses a colour. Tests: values.test.js [B-058].

## Description

The New value editor opens with no swatch selected and "Custom colour" expanded at #ffffff. Saving a catalogue value without touching the colour stores `color: "#ffffff"`, so its colour marker is invisible on the light theme.

## Steps to reproduce

1. Values › Add a value › pick "Balance" › Save.
2. GET /users/:id/values.

## Expected

A sensible default: the catalogue value's `suggested_color` (the wizard already uses it, `OnboardingWizard.js:189`), or the first palette swatch for own values.

## Actual

`{"title":"Balance","color":"#ffffff"}`. `ValueEditor.js:25`: `useState(selectedValue?.color || '#ffffff')`.

## Analysis

Default to `entry.suggested_color` when a catalogue value is picked, else a palette colour; open with that swatch selected and the custom panel collapsed.

## Acceptance criteria

- [x] Saving without choosing a colour never stores #ffffff
- [x] Picking a catalogue value preselects its suggested colour
