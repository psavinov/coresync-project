# B-057 · Edit value: the name can't be changed (field is read-only)

| Field | Value |
|-------|-------|
| **ID** | B-057 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S3 Minor |
| **Area** | Frontend · value editor (`canvas/ValueEditor.js`) |
| **Found in** | /app/values › card ⋯ › Edit value (VAL-012) |
| **Related tasks** | I-04.08 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Found by the automated test-plan run (Playwright against the `coresync-e2e` stack).
- Fixed (ef28e75). The name field is editable when editing (catalogue values keep their `template_key`); the save sends `title.trim()`; the existing duplicate check applies. The API already accepted title changes. Tests: values.test.js [B-057]. E2E: VAL-012..016.

## Description

When editing an existing value the Value name field is read-only, so a value (including your own custom one) can't be renamed.

## Steps to reproduce

1. Values › ⋯ on a card › Edit value.
2. Try to type in Value.

## Expected

The editor is pre-filled and the name can be changed; the card updates at once (VAL-012).

## Actual

`<input readonly>`; typing does nothing. `ValueEditor.js:176` sets `readOnly={!!selectedValue}` and the save body always sends `title: selectedValue.title` (line 47).

## Analysis

Allow renaming at least for custom values (and decide for catalogue ones — maybe keep `template_key` but allow a display name). Duplicate-name check already exists (line 95).

## Acceptance criteria

- [x] A custom value can be renamed; the duplicate check still applies
- [x] Sidebar, cards and goal pages show the new name
