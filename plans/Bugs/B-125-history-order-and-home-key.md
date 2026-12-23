# B-125 · Report history: two reports of the same second swap places; Home as the first key goes to the newest

| Field | Value |
|-------|-------|
| **ID** | B-125 |
| **Type** | Bug |
| **Status** | ✅ Fixed |
| **Severity** | S3 Minor |
| **Area** | Frontend (`report/ReportHistory.js`) |
| **Found in** | Specs run (REP-038, REP-041) |
| **Related tasks** | I-02.18 |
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

Two reports saved within one second have the same `created_at` in the API; the page sorted them as if the newer one were older, so the first row and "Compare with the one before" were swapped. With nothing selected, any key went to the newest report, so Home on the chart did nothing useful.

## Fix

`historyPoints` starts from the reversed list (newest first in the API) before its stable sort; Home and End jump at the first press, arrows still start on the newest. Test in `reportHistory.test.js`; specs REP-038 and REP-041.
