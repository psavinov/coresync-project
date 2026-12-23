# B-030 · "More about this field" doesn't work: it switches to "Hide help" without showing any help

| Field | Value |
|-------|-------|
| **ID** | B-030 |
| **Type** | Bug |
| **Status** | ✅ Fixed |
| **Severity** | S3 Minor |
| **Area** | Frontend · editor surface / field help (`components/common/FieldHelp.js`) |
| **Found in** | value / goal / action editors, "More about this field" toggle |
| **Related tasks** | I-04.11, I-14.14 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Reproduced in Chromium with the real app CSS (Vite dev): the help `<small>` had `display: block` both with and without `hidden`, so the text never collapsed and the toggle only changed its label.
- Cause: `FieldHelp` put Bootstrap's `d-block` on the text; `.d-block { display: block !important }` comes after reboot's `[hidden] { display: none !important }` with the same specificity, so it wins. The I-04.11 unit test passed because jsdom loads no Bootstrap CSS.
- Fix: `d-block` replaced by `styles.helpText` (`EditorSurface.module.css`: `.help-text { display: block }`, `.help-text[hidden] { display: none }`). Re-checked in the browser: collapsed `display: none`, expanded visible.
- Regression: `src/__tests__/components/editorSurface.test.js` (no `d-*` class on the text, module keeps the `[hidden]` rule; fails without the fix) and `e2e/tests/planning.spec.js` (goal help hidden → "More about this field" shows it → "Hide help" hides it; passes on the E2E stack).

## Description

In the editors, clicking "More about this field" turns the button into "Hide help", but no help text appears.

## Steps to reproduce

1. Open any editor (e.g. Values → Add a value, or Add a goal).
2. Click "More about this field" under a field.

## Expected

The field's help text expands under the button; "Hide help" collapses it again.

## Actual

The label switches to "Hide help" and nothing else changes on screen: the help text's visibility never toggles.

## Analysis

`frontend/coresync/src/components/common/FieldHelp.js`: `<Form.Text className="… d-block" hidden={!open}>`. `d-block` (`!important`) overrides `[hidden]`, so `hidden` has no visual effect. Drop the utility and give the text its own block display that yields to `[hidden]`.

## Acceptance criteria

- [x] Help text is hidden until "More about this field" is clicked, shown after, and hidden again by "Hide help".
- [x] Screen readers still get the text through `aria-describedby` while collapsed.
- [x] Unit + E2E regression tests.
