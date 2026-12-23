# B-104 · Test-plan specs broke after the beta flags and invite work (social cohort, new specs, empty E2E metrics, Firefox)

| Field | Value |
|-------|-------|
| **ID** | B-104 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S3 Minor |
| **Area** | Tests · `testplans/specs` (global setup, specs 02, 11-14, 15, 18-19) |
| **Found in** | Full spec run and BR-06 cross-browser run |
| **Related tasks** | BI-008, BI-009, BR-06 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- 11 of 290 failed in the full run; ADM-001 and PRO-001 also in the earlier run.
- All fixed; reruns pass (ADM-001 twice, COM-030 twice); Chromium, Firefox and WebKit all pass the critical journeys.

## Description

Test harness defects, no app change:

* `global-setup` turned `social` on but left targeting on the `beta` cohort; since BI-009 the Social settings and API follow the flag, so SOC-002…020 and PRO-001 failed.
* SIGN-023 read `.body` from a helper that returns the data; SIGN-022 matched both the error summary link and the field error.
* COM-030: a navigation cancelled the intercepted entitlements request ("Response has been disposed").
* ADM-001 expected charts, but the fresh E2E database has no `metrics_daily` rows.
* ACC-010 on Firefox/WebKit: Chromium-only clipboard permission names; `evaluateAll` crashes the page in Playwright's Firefox.

## Steps to reproduce

Run `testplans/specs/run.sh` on a fresh E2E stack.

## Expected

All pass.

## Actual

11 failures (see Description).

## Fix

Setup clears `targeting.cohorts` (teardown restores `beta`); SIGN-022/023 corrected; COM-030 handler ignores a cancelled request; ADM-001 computes the daily rows first; ACC-010 grants clipboard only on Chromium and reads button positions with `boundingBox`.
