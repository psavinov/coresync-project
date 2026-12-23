# B-081 · Staff two-step banner: "Turn it on" opens Settings › Account instead of the two-step setup

| Field | Value |
|-------|-------|
| **ID** | B-081 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S4 Trivial |
| **Area** | Frontend · staff MFA banner |
| **Found in** | App after login as staff without two-step (ADM-002) |
| **Related tasks** | I-13.05 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Found by the automated test-plan run (Playwright against the `coresync-e2e` stack).
- Fixed. Banner links to /settings/account?setup=mfa; TwoStepVerification starts the same flow as 'Turn on' (re-auth first if needed) once its status says off, then drops the param with replaceState. CanvasRoute's old-tab redirect (security → account) now keeps the query string; it used to drop it. Banner hides once on (existing profile.mfa_enabled). Tests: mfa.test.js and staffMfaBanner [B-081]; testplan ADM-002 checks both the banner and /settings/security?setup=mfa, passes.


## Description

The banner "Your staff role needs two-step verification before you can use staff tools." shows correctly, but "Turn it on" only navigates to /settings/account; the user has to find and click "Turn on" in the Two-step section again.

## Steps to reproduce

1. Give an account the admin role, two-step off.
2. Log in.
3. Click "Turn it on" in the banner.

## Expected

"Turn it on" opens the setup ("Set up two-step verification", after "Confirm it's you" if needed) (ADM-002, ACC-010).

## Actual

Settings › Account opens; no setup dialog.

## Analysis

Link to the account tab with an intent (e.g. `/settings/account?setup=mfa`) that starts the same flow as the section's "Turn on" button.

## Acceptance criteria

- [x] Banner link opens the setup dialog
- [x] Banner disappears once two-step is on
