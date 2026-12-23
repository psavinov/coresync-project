# I-04.23 · Accessibility statement page and release checklist

| Field | Value |
|-------|-------|
| **ID** | I-04.23 |
| **Type** | UX |
| **Status** | ✅ Done |
| **Estimate** | 0.25 d |
| **Depends on** | — |
| **Source** | [`04-ui-ux-accessibility.md`](../../04-ui-ux-accessibility.md) §4.5, 13 §13.5 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Localized `/accessibility` page with feedback contact
- [x] 2. `docs/a11y-release-checklist.md`: keyboard walkthrough, VoiceOver, NVDA, 200 %/400 % zoom, reduced motion, high contrast
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- `/accessibility` (`routes/Accessibility.js`, lazy, public; text in `landing:accessibility.*`, title "Accessibility – CoreSync"): WCAG 2.2 AA commitment, what's done, known limitations (no independent audit yet, browser-language date fields, missing RU/ES), feedback by email to `accessibility@coresync.me` with a 5-working-day answer, enforcement note. New site footer (`components/Footer.js`, `nav "Footer"`: Accessibility, Security → `/security.html`) on public pages only (hidden on /app and /settings). `docs/a11y-release-checklist.md`: keyboard, VoiceOver, NVDA, 200 % / 400 % zoom, text spacing, reduced motion, forced colours, print, content. Tests `__tests__/routes/accessibilityPage.test.js`.
- **Left (owner):** create the `accessibility@coresync.me` mailbox; RU/ES translation of the statement; run the checklist once by hand and record it.
- RU/ES statement approved with the rest of the translations; the "translations are drafts" limitation removed from the statement (en/ru/es). **Left (owner):** create `accessibility@coresync.me`; run `docs/a11y-release-checklist.md` once by hand and record it.
- (batch 9): owner signed off: `accessibility@coresync.me` mailbox and the first manual run of `docs/a11y-release-checklist.md` (run log added; statement "Last reviewed"). Closed.

## Value

Users know the accessibility commitment and how to report problems (European Accessibility Act); releases get a manual check.

## Acceptance criteria

- [x] Page linked from the footer

