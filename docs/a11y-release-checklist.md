# Accessibility release checklist (I-04.23)

Run before every release that changes the UI, on a production build (`npm run build && npx vite preview`). Automated
checks already run in CI (`npm run -s test:coverage` with axe-core, `npm run -s lint` with jsx-a11y,
`npm run -s check:contrast`); this list covers what they can't see. Record the result in the release notes and
update the "Last reviewed" date in `frontend/coresync/src/routes/Accessibility.js` when anything changed.

Pages to cover: landing, sign-up / log-in, Today (`/app`), values grid (`/app/values`), a value's goals, a goal page,
report (`/app/report`, history, compare), weekly review (`/app/review`), settings, `/accessibility`.

## Keyboard only (no mouse)

- [ ] Tab from the top: "Skip to content" appears first and moves focus to `<main>`.
- [ ] Every control is reachable in a sensible order and has a visible focus ring; no focus trap outside dialogs.
- [ ] Dialogs and drawers: focus moves in, Tab stays inside, Escape closes, focus returns to the opener.
- [ ] Menus (⋯ on value cards and actions): open with Enter/Space, arrows move, Escape closes.
- [ ] Values: "Move up / Move down" reorders without dragging; the new position is announced.
- [ ] Date fields can be typed; the colour picker swatches move with the arrow keys and the hex field accepts input.
- [ ] Weekly review: the stepper buttons work and focus lands on each step's heading.

## Screen readers

- [ ] **VoiceOver** (macOS Safari): rotor lists one h1 per page, landmarks are named (Main, App sections, Your
      values, Footer), buttons and links read their purpose ("Options for "Call mom"", "Update deadline: Run 5k").
- [ ] **NVDA** (Windows Firefox or Chrome): same walk; toasts, "Saved", reorder and check-in results are announced;
      skeletons read "Loading…" once, not their shapes.
- [ ] Charts (report focus, history): the image name summarises, the numbers table under "Show the numbers" reads well.

## Zoom and small screens

- [ ] 200 % browser zoom: nothing overlaps or is cut off; no horizontal scrolling of text.
- [ ] 400 % zoom (≈ 320 CSS px wide): single column, every action still reachable (WCAG 1.4.10).
- [ ] Text spacing bookmarklet (line height 1.5, letter spacing 0.12 em): no clipped labels.

## Motion, contrast, colour

- [ ] macOS "Reduce motion" / Windows "Show animations off": no entrance animations, skeletons don't pulse, scrolling
      jumps instead of gliding.
- [ ] Windows High Contrast / `forced-colors`: logo, focus rings, chips and chart lines stay visible.
- [ ] Dark and light theme: status chips show icon + text, not colour alone.
- [ ] Print the report (Save as PDF): one column, no buttons, cards not split.

## Content

- [ ] New copy is plain language; new error messages say how to fix the problem.
- [ ] RU / ES: no untranslated strings on changed screens (pseudo-locale `en-XA` in `npm start` helps find them).

Run log: first full manual run, signed off by the owner (I-04.23).

Problems found: fix before release, or list them under "Known limitations" on `/accessibility` with a date.
