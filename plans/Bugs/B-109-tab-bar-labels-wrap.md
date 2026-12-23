# B-109 · Mobile bottom tab bar: labels don't fit on one line ("Community" when selected, Russian labels)

| Field | Value |
|-------|-------|
| **ID** | B-109 |
| **Type** | Bug |
| **Status** | ✅ Fixed |
| **Severity** | S4 Trivial |
| **Area** | Frontend · app shell / bottom tab bar (`shell/BottomTabBar.js`, `shell/navItems.js`, `Shell.module.css`, `locales/*/common.json`) |
| **Found in** | /app/*, viewport ≤ 991 px, `social` flag on (five tabs) |
| **Related tasks** | I-04.02, DS-24, I-06.20 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Done. Mobile visual baselines (`e2e/visual/__screenshots__/*-375*`) that show the tab bar need a refresh on the next visual run.

## Description

On mobile the bottom tab bar's labels (Today · Values · Report · Community · Profile) don't always fit on one line: "Community" wraps when it is the selected (bold) tab even in English, Russian labels wrap more.

## Steps to reproduce

1. Viewport 390 px, `social` on, open Community.

## Expected

Every label on one line.

## Actual

"Community" breaks onto a second line (DS-24's `overflow-wrap: anywhere`).

## Analysis

Five equal tabs leave (viewport / 5 − 4 px) per label: 60 px at 320, 68 at 360, 74 at 390. At 14 px the widest bold labels measured 79 px (en "Community"), 78 (es "Comunidad"), 88 (ru "Сообщество"). At 12 px: 68 / 67 / 77.

Decision (with the reporter): smaller font, not ellipsis as the main fix — an ellipsis cuts the only text naming the tab. Fix:
- Tab labels 12 px (0.75rem, the platforms' tab-bar size), `white-space: nowrap`; ellipsis only as the fallback below 360 px or with enlarged text.
- `tabLabelKey` on nav items: a short tab label where the full one can't fit; ru Community tab is "Люди" (header and page title keep "Сообщество").

Verified in Chromium with five tabs (Community active): en, es and ru fit on one line at 360 and 390 px; at 320 px only the active "Community"/"Comunidad" gets an ellipsis.

## Acceptance criteria

- [x] All tab labels on one line from 360 px, in en, es and ru, selected or not.
- [x] `longStrings.test.js` "[B-109] bottom tab labels…".
