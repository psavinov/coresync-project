# B-098 · Monthly / Yearly buttons on /pricing touch each other

| Field | Value |
|-------|-------|
| **ID** | B-098 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S4 Trivial |
| **Area** | Frontend · design system / pricing |
| **Found in** | owner report; /pricing |
| **Related tasks** | E-10.11, DS-10, B-003 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Reported by the owner; fixed the same day.

## Description

The billing interval switch (Monthly / Yearly) shows its two buttons with no space between them.

## Steps to reproduce

1. Open /pricing.

## Expected

A small gap between the buttons.

## Actual

Measured at 1280 px: the first button ends at x = 158, the second starts at x = 158.

## Analysis

The trimmed Bootstrap build doesn't include the button-group partial, so `.btn-group` was a plain block and B-003's
spacing rule deliberately skips buttons inside groups. Fix (`styles/utilities.css`): `.btn-group` /
`.btn-group-vertical` are inline flex containers with a 4 px gap (`--cs-space-1`), and grouped buttons keep their
own radius. Rule added to Design-System §4 (Space) and §6 (segmented control).

## Acceptance criteria

- [x] 4 px between Monthly and Yearly (measured: 158 → 162), each with 10 px corners
- [x] Rule in the design system docs
- [x] Regression test `__tests__/util/buttonGroups.test.js`; visual suite unchanged (51 pass)
