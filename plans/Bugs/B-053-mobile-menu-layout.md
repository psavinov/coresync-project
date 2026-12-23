# B-053 · Mobile menu: language and theme rows out of line, no padding, chosen language unreadable in light theme

| Field | Value |
|-------|-------|
| **ID** | B-053 |
| **Type** | Bug |
| **Status** | ✅ Fixed |
| **Severity** | S3 Minor |
| **Area** | Frontend · header / mobile menu (`components/Header.module.css`, `components/ProfileBar.js`) |
| **Found in** | Any page at phone width › ☰ menu |
| **Related tasks** | I-04.02, I-01.04, I-09.20, I-04.21 |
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

In the ☰ sheet at phone width the rows don't line up and some touch the sheet's edge: the language toggle sat flush
at the left edge (x = 15 px), the theme toggle at 22 px, the page links at 35 px and the profile toggle at 52 px. In the
light theme the open language list showed the chosen language as a blank blue bar.

## Steps to reproduce

1. Narrow the window below 992 px (or use a phone); log in; open ☰.
2. Compare the left edges of EN, the links, the theme icon and the profile; open EN in the light theme.

## Expected

Every row starts at the same inset from the sheet's edge, and the chosen language reads clearly (as in the dark theme).

## Root cause

- `.navbar-mobile>ul.top-nav>li { padding: 0 }` out-specified the intended `.navbar-mobile .lang-item/.theme-item
  { padding: 10px 20px }`, so both rows lost their inset; the theme toggle also kept its centred 44 px header box.
- The profile toggle carried a desktop `ms-4` (24 px) plus the button's own padding, and its light-blue header colour.
- `.navbar-mobile :global(.active) { color: var(--cs-primary) }`, meant for the current page link, also matched the
  chosen language's `.dropdown-item.active`: primary text on a primary highlight.

## Fix

- `Header.module.css`: one inset for every row, on the `li` (`.navbar-mobile.nav>ul.top-nav>li { padding: 0 20px }`,
  specific enough to beat `li.auth-item { padding-left: 0 }`); the links drop their own horizontal padding; the
  language, theme and profile toggles align left, without the 44 px minimum width or the button padding, in the text
  colour; the active-colour rule is limited to `.lnk.active`. A duplicate "no underline in the sheet" rule was dropped.
- `ProfileBar.js`: `ms-4` → `ms-lg-4` (desktop bar only; the sheet is below 992 px).
- CSS budget: the first version pushed the app CSS 29–93 bytes over the 35 KB gzip budget (`check-budget.mjs`), which
  broke `docker compose build web`; the reworked rules end at 35,834 B (2 B less than before the bug fix).

## Tests

- `cssArchitecture.test.js`: "[B-053] mobile menu: one left edge for every row; the chosen language stays readable"
  (fails without the fix).
- Frontend suite green (1310 tests). Checked in a real browser at 390 px, logged in (light and dark) and logged out:
  all rows start at 35 px (logged out too: Log in / Sign up), "English ✓" is readable in light; the desktop header is
  unchanged. `npm run build` (with the budget check) and `docker compose build web` pass.
