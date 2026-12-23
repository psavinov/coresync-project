# B-092 · "Emails are bouncing" banner is hidden under the fixed header

| Field | Value |
|-------|-------|
| **ID** | B-092 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S3 Minor |
| **Area** | Frontend · shell / EmailBanner |
| **Found in** | testplans 23 ERR-006, any app page with `email_status: undeliverable` or a pending email change |
| **Related tasks** | I-11.12, B-018 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Reproduced by ERR-006 (`.results/22-24-ERR-006-…/test-failed-1.png`); filed.

## Description

When emails to the user bounce, the banner asking them to update their address is drawn behind the fixed header:
only an empty strip shows below the header, and "Update email" can't be clicked.

## Steps to reproduce

1. Set the user's `email_status` to `undeliverable`; open `/app` at 1280 px.

## Expected

The banner below the header, readable, "Update email" opens Settings › Profile.

## Actual

Text and link hidden under the header; a click lands on the header (Playwright: "header … intercepts pointer
events").

## Analysis

`components/shell/EmailBanner.js` renders `<Notice banner>` at the top of the page flow, outside the area offset
for the `fixed-top` header (compare the verify banner, which moved into the banner slot in DS-21). The pending
email-change message (B-018) uses the same banner, so it is hidden too. Fix: render it in the same place as the
verify banner, or offset it by the header height.

## Fix

Shell banners moved into the page's scrolling area (`components/shell/ShellBanners.js`, with B-093). ERR-006 passes.

- Fixed on request.

## Acceptance criteria

- [x] ERR-006 passes; the pending-change message is visible too.
