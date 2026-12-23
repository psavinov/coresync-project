# B-001 · Light theme looks almost dark, with poor text contrast

| Field | Value |
|-------|-------|
| **ID** | B-001 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S2 Major |
| **Area** | Frontend · theme / app shell |
| **Found in** | Every app page (/app, /app/values, /app/goals/:id, /app/report, …), light theme |
| **Related tasks** | I-09.01, I-09.16, I-04.20 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally (light theme, Today and values grid)
- [x] 2. Fix
- [x] 3. Regression test (contrast / no scrim on app pages)
- [x] 4. Verified by eye in light and dark, docs/plans updated, bug marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Fixed (e295756, follow-ups in 94b8836). `.canvas` now uses `background: var(--cs-bg); color: var(--cs-text)`; the `.canvas:before` scrim is gone (`--cs-overlay` stays for the landing hero and dialog backdrops). Found while verifying: the app header was transparent and relied on the scrim — now it is a solid band everywhere except over the landing photo (`overHero` in `Header.js`); the email notice became sticky so top-aligned pages aren't hidden under it, and its Resend button is `outline-secondary` (readable in dark). Tests: `cssArchitecture.test.js` [B-001], `appShell.test.js` [B-001]. Checked by eye in Chrome (light + emulated dark): Today, value page, goal page.

## Description

With the light theme selected, the app area is dark grey, close to the dark theme, and text on it is harder to read than in the dark theme.

## Steps to reproduce

1. Log in, choose **Theme: Light** in the header.
2. Open Today (`/app`) or Values (`/app/values`).

## Expected

Light surfaces (`--cs-bg` / `--cs-surface`) with dark text, as in the design tokens; contrast ≥ 4.5:1.

## Actual

The whole canvas is covered by a dark translucent layer; dark text sits on a dark background.

## Analysis

`frontend/coresync/src/canvas/canvas.module.css`: `.canvas:before` paints `var(--cs-overlay)` (slate-900 at 70 %) over the entire app area in **both** themes. It was the scrim for the old photo background, which the app pages no longer have; I-04.20 raised the light scrim from 0.6 to 0.7, making it darker. Fix: drop the scrim on app pages (plain `--cs-bg` background), keep `--cs-overlay` only where text sits on a photo (landing hero), and check page text colours against `--cs-bg`.

## Acceptance criteria

- [x] Light theme app pages use light surfaces; all text ≥ 4.5:1 on them
- [x] Dark theme unchanged
- [x] Landing hero text still ≥ 4.5:1 over the photo
