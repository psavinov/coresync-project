# B-087 · Values tip never shows: tips and the install prompt share the `coresync.visits` key

| Field | Value |
|-------|-------|
| **ID** | B-087 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S3 Minor |
| **Area** | Frontend · tips (hints) / install prompt |
| **Found in** | testplans 17 TIP-001 (spec `16-17.spec.mjs`), run |
| **Related tasks** | DS-20, DS-21, I-04.24 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Reproduced by TIP-001.
- Fixed: the tips count visits under `coresync.hintVisits` (exported `VISITS_KEY` in `src/hints/HintsProvider.js`). Old `{"values":n}` values under `coresync.visits` are read by the install prompt as NaN once and then overwritten with a number, so no migration is needed. Regression: `hints.test.js` › "visit counts (B-087)" (fails on the old key), TIP-001 passes.

## Description

The "Put first things first." tip on Values (shown from the second browser session that opens Values) never appears.
The install prompt's "show after 3 visits" count is reset too.

## Steps to reproduce

1. A new account with 2+ values opens the app (Today), then Values.
2. Close the browser, open it again, open Values, wait 3 s.

## Expected

The Values tip shows in the second session.

## Actual

No tip. `localStorage['coresync.visits']` flips between `"5"` (install prompt) and `{"values":1}` (tips).

## Analysis

DS-20 added `useVisitCount` in `src/hints/HintsProvider.js` with `VISITS_KEY = 'coresync.visits'`, the key
`src/components/shell/InstallPrompt.js` has used since I-04.24 for a plain number. The install prompt writes
`String(n)` on every app load; the hints reader gets a non-object and starts from `{}`, so `values` never passes 1.
The install prompt reads `Number('{"values":1}')` = NaN and restarts at 1, so it never reaches `MIN_VISITS` either.
Fix: give the tips their own key (e.g. `coresync.hintVisits`); optionally migrate.

## Acceptance criteria

- [x] The Values tip shows from the second session that opens Values (TIP-001 passes).
- [x] The install prompt's visit count keeps counting (unit test with both hooks mounted).
