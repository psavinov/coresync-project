# B-071 · Settings › Profile: empty Name shows a raw toast "Name must be at least 1 characters." instead of an error next to the field

| Field | Value |
|-------|-------|
| **ID** | B-071 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S4 Trivial |
| **Area** | Frontend · settings profile form; Backend · profile validation message |
| **Found in** | /settings/profile (PRO-005) |
| **Related tasks** |  |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Found by the automated test-plan run (Playwright against the `coresync-e2e` stack).
- Fixed. Settings uses `useFieldErrors` for Name: Save with an empty name marks the field invalid with 'Enter your name.' (en/ru/es), focuses it (switching back to Profile from Account) and sends nothing. The raw text came from the frontend template errors:validation.min_length with min 1; `fieldMessage` now uses the 'required' template for min_length 1. Tests: settingsTabs [B-071], errorMapping; testplan PRO-004/005/017 passes.


## Description

Clearing Name and pressing Save is refused by the server, but the only feedback is a toast containing the server's raw validator text (with broken grammar); the Name field isn't marked invalid.

## Steps to reproduce

1. Settings › Profile.
2. Clear Name.
3. Save.

## Expected

An error next to Name (e.g. "Enter your name."); nothing is saved (PRO-005).

## Actual

Toast "Name must be at least 1 characters."; Name has no `aria-invalid`, no message under it. Nothing is saved (correct).

## Analysis

Validate required Name on the client before sending, and map the server's field error to the field (like the sign-up form should — see B-061). Fix the server message pluralisation or give it a code with a translated message.

## Acceptance criteria

- [x] Empty Name shows a translated error under the field, field marked invalid
- [x] No raw server text in the toast
