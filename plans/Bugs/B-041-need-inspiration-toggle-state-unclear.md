# B-041 · "Need inspiration?" button looks the same open or closed; not clear a second click hides the ideas

| Field | Value |
|-------|-------|
| **ID** | B-041 |
| **Type** | Bug |
| **Status** | ✅ Fixed |
| **Severity** | S3 Minor |
| **Area** | Frontend · goal editor / suggestions (`canvas/GoalInspiration.js`, `canvas/ActionSuggestions.js`, `canvas/canvas.module.css`) |
| **Found in** | Goal editor › "Need inspiration?"; goal page › "Suggested actions (n)" |
| **Related tasks** | I-03.12, I-03.13, I-04.11 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Done.

## Description

Clicking "Need inspiration?" opens the list of goal ideas, but the button doesn't change at all, so nothing says it is
now "on" or that clicking it again closes the list.

## Steps to reproduce

1. Open a value › Add a goal.
2. Click "Need inspiration?".

## Expected

The control shows it is open and how to close it.

## Actual

Same outline button, same label; the ideas appear below as loose text. State is exposed only as `aria-expanded`.

## Analysis

A disclosure with no visible state. Options considered: change the label ("Hide ideas") — clear, but the accessible name
then flips while `aria-expanded` already says the same, and tests/translations churn; colour alone — fails WCAG 1.4.1;
shadow — too subtle. Chosen (standard disclosure pattern, several cues together):

1. **Chevron** after the label, pointing down when closed and flipping up when open (reduced-motion: no animation).
2. **Pressed look** while open: primary-tinted background, primary border and text (`--cs-primary-subtle` /
   `--cs-primary`), so the button reads as "on" — not by colour alone, the chevron carries it too.
3. **The panel is framed and attached**: a bordered card in the same primary colour directly under the button, so the
   ideas visibly belong to it.
4. **An explicit "Hide ideas" link** in the panel's top-right corner, so closing doesn't depend on discovering that the
   toggle toggles.

The label and accessible name stay the same; `aria-expanded` keeps announcing the state. The same treatment is applied to
"Suggested actions (n)" for consistency (it was a bare link-style button).

## Acceptance criteria

- [x] Open toggle has a tinted pressed look and an up chevron; closed has a down chevron.
- [x] The open panel is framed under the button and has a "Hide ideas" link (en/ru/es) that closes it.
- [x] The toggle still closes it; `aria-expanded` follows. Test: `__tests__/canvas/goalInspiration.test.js` (B-041).
