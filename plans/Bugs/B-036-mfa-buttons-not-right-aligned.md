# B-036 · Settings › Account: "New recovery codes" / "Turn off" aren't right-aligned like the other buttons

| Field | Value |
|-------|-------|
| **ID** | B-036 |
| **Type** | Bug |
| **Status** | ✅ Fixed |
| **Severity** | S4 Trivial |
| **Area** | Frontend · settings / two-step verification (`components/TwoStepVerification.js`, `styles/vendor.css`) |
| **Found in** | Settings › Account, two-step verification row (2FA on) |
| **Related tasks** | I-13.04, I-05.07 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Cause: `.cs-setting-row > div { flex: 1 1 14rem }` is meant for the text column, but the two-step row wraps its buttons in a `<div>` too (other rows have a single bare `<Button>`), so the button group grew and its buttons sat on its left.
- Fix: the group gets `cs-setting-actions` (`flex: 0 1 auto; justify-content: flex-end`).
- Verified in Chromium (API mocked, 2FA on): "Turn off" ends at the same x as "Change password", "Add a passkey", "Download my data". Layout-only: no unit test (jsdom has no layout); covered by the visual check.

## Description

With two-step verification on, its two buttons sit mid-row instead of at the right edge like every other button on the tab.

## Acceptance criteria

- [x] Both buttons right-aligned with the other rows' buttons (desktop width checked; narrow-screen wrapping not re-checked).
