# DS-01 · Visual audit: screen inventory (baseline)

Screenshots: `audit/before/<width>-<theme>/<screen>.png`, 28 screens × 375 / 768 / 1280 px × light / dark = **166 PNGs** (`community` renders Today: the feature is off for the seeded plan; `value-editor` at 1280 and `nav-menu-open` at 1280 don't exist by design). Regenerate with `AUDIT_DIR=… npm run design:audit` (E2E stack up). DS-24 writes `audit/after/` the same way.

Screens: landing (+ cookie notice), nav menu open (375/768), login dialog, help, what's new, accessibility, privacy, terms, 404, onboarding, Today (empty and seeded), values, value detail, value editor, goal detail, goal editor, map, report, report history, weekly review, community, settings × 6 tabs.

## 1. What reads as stock Bootstrap / template (by component)

| Component | Where | Today | Code count | Restyled in |
|-----------|-------|-------|-----------:|-------------|
| Outline buttons | Goal detail (Edit goal · Mark as achieved · Delete goal), target cards ("Mark Minimum reached" ×3), report header (Weekly review · History · Save as PDF), settings Close | Default `outline-secondary/primary/danger`, 1 px grey border, small; three equal-weight outline buttons side by side with Delete next to Edit | `variant="outline-*"` 54 · `btn-outline-*` 27 | DS-10 |
| Filled primary buttons | Today "Plan an action", report "Add targets" ×3 + "Review importance", values "Add a value" | Bootstrap blue fill, 6 px radius; **several primaries on one screen** (report: 4) | explicit `variant="primary"` 22 | DS-10, DS-15 |
| Link buttons | "Hide for 30 days" (×4 on report), "Add action", "Skip setup", "Custom colour", "More about this field" (×3 in value editor) | Underlined Bootstrap links used as actions | `variant="link"`/`btn-link` 43 | DS-10, DS-22 |
| Header | All pages | Template: **UPPERCASE** nav (HOME · ABOUT · PRICING · CONTACT, TODAY · VALUES · REPORT), outline pill "LOG IN / SIGN UP", icon-only language and theme dropdowns (🌐 EN ▾, 🖥 ▾) with no visible label, red badge on the bell | `text-transform: uppercase` 6 + `text-uppercase` 6 (Header, landing, ProfileBar, Shell) | DS-07, DS-14 |
| Mobile menu | 375 / 768 | White (light) / slate (dark) dropdown panel over the hero, uppercase items, the theme picker is an unlabeled monitor icon | — | DS-14 |
| Landing hero | `/` | Template hero: centred **"WELCOME TO CORESYNC"** all caps, small ghost pill "GET STARTED" (weakest element on the page), Fuji photo; at 1280 a white band under the hero (light) | — | DS-16, DS-17, DS-25 |
| Cards | Values grid, target cards, report sections, settings | Bootstrap card look: 1 px border + radius, no hierarchy; value card has a 4 px value stripe (good, keep) and **five green dots** for weight in the success green | — | DS-12 |
| Alerts / banners | Email-confirm banner (amber), Today insight (teal), "Action ideas: available on Advanced" (grey), report notes | Default `Alert` colours; email banner shows the **full address**, wraps to 5 lines at 375 and pushes content below the fold | `<Alert` 27 | DS-13 |
| Modals | Settings, value/goal editors, login | Default modal: 0.5 rem radius, grey header rule; **settings is a modal over the app** with pill tabs that wrap to **3 rows at 375** and 2 rows at 768 | `<Modal` 76 | DS-14, DS-15 |
| Tabs / pills | Settings, onboarding steps | Bootstrap nav-pills (settings), plain text step list (onboarding) with no progress indication | — | DS-14 |
| Form controls | Settings, editors | Default 38 px inputs, native date input, Bootstrap range slider for importance, radio "Choose from the catalogue / Add your own" | — | DS-11 |
| Chips | Value catalogue | Outline pills, small; selected state "Health ✓" barely different | — | DS-12 |
| Progress / data | Report bars (importance vs effort), focus chart, check-in squares (0 0 0 1) on target cards | Bootstrap-blue + green bars; tiny numbered squares | `ProgressBar/Badge/ListGroup/Table` 3 | DS-12 |
| Map | 1280 | Green filled "Health" node + outline "Run 5k"; "needs a wider screen" message below 1024 (fine) | — | DS-12 |
| Raw style values | Module CSS | raw px radius 3 · raw shadow 1 · raw transition durations 12 · raw px font sizes 22 · letter-spacing 4 | — | DS-08, DS-07 |

## 2. Layout findings (for DS-15)

1. **No page header on app pages.** Today, Values, Report have no visible page title or purpose line; the first thing is a summary line ("1 of 1 done today") or a button. (The `h1` exists for screen readers only on some pages.)
2. **Desktop wastes space.** At 1280 every app page is a narrow centred column (≈ 250–450 px of content) next to a 110 px values sidebar; the values grid shows one 110 px card in the middle of 1 000 px of empty space.
3. **Primary-action placement varies:** above content (values), below an empty state (Today), inline in rows (report), in the page body next to the title (goal detail). No FAB/sticky footer pattern on mobile apart from `AddFab` (not visible in the seeded screens).
4. **Several primary actions per screen** (report: 4 filled buttons; goal detail: 3 outline buttons of equal weight with Delete adjacent to Edit).
5. **Settings as a modal** instead of a page: no deep-link context, tabs wrap, Close + Save in the footer of an autosaving form.
6. **Mixed alignment:** Today and onboarding centre-aligned text blocks; report and goal detail left-aligned cards; the value card centres its content.
7. **Card in card:** report sections inside cards that contain bordered rows; target cards inside the goal "Targets" block.
8. **Email banner** dominates the top of every page for unverified users on mobile (5 lines, the full e-mail address).
9. **Repeated helper links** ("More about this field" ×3 in the value editor, "Hide for 30 days" ×4 on the report) add noise.

## 3. Theme findings

| Theme | Finding |
|-------|---------|
| Light | Header is a dark slate bar on every app page (heavy against the light page); page background and cards are nearly the same white; sidebar has no surface difference |
| Dark | Flat: header, page and cards are all navy within a few % of each other; elevation reads only through thin borders; amber email banner turns muddy brown; primary buttons are light blue with dark text (good, keep) |
| Both | The value stripe and weight dots use success green regardless of the value's own colour in the seeded data (Health = default green); status colours and value colours collide |

## 4. Mobile findings (375 / 768)

- Settings tabs wrap to 3 rows (375), 2 rows (768).
- Header icon-only controls (language, theme) at 768 are inside the menu as unlabeled icons.
- Email banner 5 lines; report at 375 shows a loading state longer than other pages (screenshot caught "Loading your report…").
- Map isn't available below 1024 px (message + link; acceptable, but the "Map" button still shows on the values page at 1280 only, consistent).
- Touch targets: check-in squares and "…" menus on cards look < 44 px (measure in DS-10/DS-12).

## 5. Colour used for decoration only

Weight dots in success green; the teal Today insight background (info colour used as a decorative block); the red notification badge visible even for informational items; the template's navy header bar.

## 6. Items raised

- DI-004: Login dialog stays open after navigating away from `/?login=1` (seen while scripting the audit; verify and file a bug if confirmed).
- DI-005: Value editor defaults importance to 1, not 3 (UX default; DS-23).
