# B-093 · The "How likely are you to recommend CoreSync" survey is partly under the header and the values sidebar

| Field | Value |
|-------|-------|
| **ID** | B-093 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S3 Minor |
| **Area** | Frontend · shell banners / MicroSurvey |
| **Found in** | owner report; testplans 17 SUR-001 |
| **Related tasks** | I-14.13, DS-20, B-092 |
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

The in-app NPS survey panel is drawn partly behind the fixed top bar and the values sidebar.

## Steps to reproduce

1. An account older than 30 days opens the app at 1280 px.

## Expected

The survey panel fully visible, below the top bar and right of the sidebar.

## Actual

Its top is under the header and its left edge under the sidebar.

## Analysis

CanvasRoute rendered the shell's banners (MicroSurvey, EmailBanner, OfflineBanner, InstallPrompt) in the shell's plain flow, at the top of the page, where the fixed header and the fixed sidebar cover it. Same cause as B-092.

## Fix

New `components/shell/ShellBanners.js` renders the four banners at the top of the page's own scrolling area (`canvas-container`, which already clears the header and the sidebar) in MyCoreSync and in Community; they scroll away with the page. SUR-001 spec checks the panel's box against the header and the sidebar.

## Acceptance criteria

- [x] SUR-001 passes.
