# B-082 · Social & privacy: a change made less than half a second before leaving is lost

| Field | Value |
|-------|-------|
| **ID** | B-082 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S3 Minor |
| **Area** | Frontend · settings social (autosave) |
| **Found in** | /settings/social (SOC-022, while fixing B-072) |
| **Related tasks** | B-072 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Found while re-running SOC-011..014/022/024 for B-072: once the flag check passed, the spec reached its reload step and the life stage was gone.
- Fixed. SocialPrivacySettings sends any pending patch at once on unmount and on window 'pagehide' via updateProfileFieldsAPICall(..., { keepalive: true }); pending is cleared first so the timer or a second event sends nothing more. client.js request() gained a `keepalive` option (fetch keepalive); characterization snapshot updated for the new parameter only. Tests: socialPrivacySettings [B-082] ×2; testplan SOC-011..014/022/024 now reloads at once and checks the last change survived. It fails without the fix and passes with it.


## Description

`SocialPrivacySettings.js` collects edits in `pending` and saves them 500 ms after the last change (`SAVE_DELAY_MS`). The unmount cleanup only does `clearTimeout(timer.current)`, so if the user closes Settings, switches tab, navigates or reloads within that window, the pending edit is never sent. The control still showed the new value, so nothing tells the user it was lost.

## Steps to reproduce

1. Settings › Social & privacy.
2. Choose a Life stage (or tick a "Show on your card" option) and reload or close Settings at once.
3. Open Social & privacy again.

## Expected

The change is saved.

## Actual

The previous value is back.

## Analysis

On unmount (and on `pagehide` for a reload or a closed tab), send any `pending` patch at once instead of dropping it. For `pagehide` the request needs `keepalive: true` so the browser completes it while the page unloads. Check that the API client can pass `keepalive`.

## Acceptance criteria

- [x] A change followed at once by closing Settings or switching tab is saved
- [x] A change followed at once by a reload is saved
- [x] No extra request when nothing is pending
