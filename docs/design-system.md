# CoreSync design system

How CoreSync looks, reads and behaves. Source of truth for values: `frontend/coresync/src/styles/tokens.css`. Every
token, component and state is on one page in the **design gallery** at `/dev/design` (dev server, and builds with
`VITE_DESIGN_GALLERY=1`; `?theme=light|dark` forces a theme). Guards that keep this page true are listed in
[Guards and budgets](#guards-and-budgets).

## Principles

CoreSync is **values-first planning**: what matters to you (values, importance 1–5) → what you aim for (goals with
minimum / target / stretch) → what you do today (actions, check-ins) → whether effort and importance are *in sync*
(the report and its alignment score). It's a calm tool you open for a minute a day, not a productivity race.

| Idea | How it shows |
|------|--------------|
| **Core**: stable, personal values | Deep blue as the structural colour (primary actions, links, focus); calm space; quiet surfaces |
| **Dawn**: today, energy, stretch | Warm amber, **one element per screen**: today's progress ring, the stretch level, the landing call to action |
| **Sync**: effort matches importance | Teal for alignment (score dial, "in balance"); the core-and-orbit motif in art, loader and dividers |
| **Personal** | Each value's colour as a 4 px stripe or a dot on neutral surfaces, never as a large background |
| **Kind, not gamified** | No confetti, no red badges for "missed"; skipping is fine; success is a tick and a short message |

Personality: calm · clear · encouraging · grounded.

Clarity comes before hints: fix the screen first (labels, empty states, defaults, layout), and add a tip only for a
concept that's new to most people or an interaction you can't see (swipe, drag).

## Colour

Components use **semantic tokens only**. The primitive ramps (`--cs-core-*`, `--cs-dawn-*`, `--cs-sync-*`,
`--cs-ink-*`) are internal to `tokens.css` (stylelint rejects them anywhere else), and raw hex only lives there too.

| Token | Use | Daylight | Night |
|-------|-----|----------|-------|
| `--cs-bg` | Page | Ink 50 | Ink 950 |
| `--cs-surface` / `--cs-surface-2` | Cards, dialogs / raised, hover, inputs in Night | white / Ink 100 | Ink 900 / Ink 800 |
| `--cs-text` / `--cs-text-muted` | Body / secondary text | 16.3:1 / 7.5:1 | 14.1:1 / 6.9:1 |
| `--cs-primary` (+ `-hover`, `-subtle`, `--cs-on-primary`) | "You can act here": buttons, links, active nav, focus | Core 600, white text | Core 400, dark text |
| `--cs-dawn` (+ `--cs-dawn-hover`, `--cs-on-accent`) / `--cs-dawn-text` | The one highlight per screen / Dawn as text | Dawn 400 / Dawn 600 | Dawn 300 |
| `--cs-sync` / `--cs-sync-text` | Alignment | Sync 500 / 600 | Sync 400 |
| `--cs-success`, `--cs-danger`, `--cs-info`, `--cs-warning-text` / `-bg` | State, always with an icon and text | | |
| `--cs-border` / `--cs-border-strong` | Hairlines / input and control borders (≥ 3:1) | | |
| `--cs-focus-ring` | 2 px gap + 2 px Core | | |
| `--cs-stripe` | Value stripe width (4 px) | | |

Rules: colour carries meaning, never decoration alone; one Dawn element per screen; Night isn't inverted Daylight
(surfaces get lighter as they rise, shadows nearly vanish, primary turns light blue with dark text). The value palette
(12 swatches) keeps ≥ 3:1 on both surfaces. `npm run check:contrast` checks every text pair in both themes.
A link inside running text (`p a` without a class) is underlined, so colour is never its only cue.

## Type

Inter Variable (self-hosted, Latin + Cyrillic). Headings are Inter with tighter tracking, weight 650. Scale (rem):
0.8125 caption · 0.875 small · 1 body · 1.125 lead · 1.25 h4 · 1.5 h3 · 1.875 h2 · 2.375 h1 · 3 display (landing hero
only; 2.25 on phones). Line height 1.5 body, 1.25 headings, 1.1 display. Body and inputs never below 16 px; body text
≤ 68 ch; numbers in reports `tabular-nums`; sentence case everywhere.

## Space, shape, elevation, motion

| Tokens | Values | Rule |
|--------|--------|------|
| `--cs-space-1…8` | 4 · 8 · 12 · 16 · 24 · 32 · 48 · 64 px | Inside components 8–16; between blocks 16–24; between sections 32–48 |
| `--cs-radius-sm / md / lg / xl / pill / round` | 6 · 10 · 12 · 16 · pill · 50 % | Chips · buttons, inputs, menus · cards · dialogs, sheets · chips, badges · avatars |
| `--cs-shadow-sm / md / lg` | raised · menus, popovers · dialogs | Cards are a hairline, no shadow; Night elevates by surface tone |
| `--cs-duration-fast / base / slow` | 120 · 200 · 280 ms, `--cs-ease` | `prefers-reduced-motion`: no movement; only the loader loops (and stands still under reduced motion) |

## Layout

Every screen answers, top-down: *where am I* (title + one-line purpose) → *what's the state* (summary, progress) →
*what can I do* (content and actions).


- **Page header.** Every app page starts with `components/layout/PageHeader`: optional back link, the page title (the route's `h1`), a one-line purpose (`common:page_purpose.*`) and the page's actions on the right. Under the Settings dialog the header drops to `h2` (`PageHeadingLevel`), and the shell keeps a hidden `h1`.
- **One primary per screen.** A page has at most one filled button. On phones, screens with the floating **+** (Values, a value's goals) hide the header's primary. On the report only the top next step is primary.
- **Destructive actions go into the ⋯ menu** (e.g. Delete goal), not next to Edit.
- **Editors** are one column, at most 640 px wide, with a footer that never scrolls away (`EditorSurface`).
- **Wizards** (onboarding) show "Step n of N" with a segmented bar. Below 992 px the step buttons sit in a sticky row (`.cs-sticky-actions` inside `.cs-has-sticky-actions`). On desktop they stay in the flow, because a sticky row would cover the choices.
- Sub-sections inside a page use `h2` (styled `h5`/`h6` as needed); never skip a level.
- **Templates:** *app page* (header, optional summary, content; max 1120 px) · *editor* (drawer on desktop, full-screen
  sheet on phones) · *settings* (section nav on desktop, list → detail on phones) · *marketing* (full-bleed hero,
  then alternating sections, max 1200 px).
- **Proximity over borders:** group with space first, then a hairline, then a card. Never a card inside a card.
- **Touch:** targets ≥ 44 × 44 px; the bottom tab bar and the floating + never cover content, toasts or tips.
- **Empty states** are part of the layout: a small illustration, one sentence on what the list is for, one button
  that creates the first item.
- **Breakpoints:** `< 576` phone (list → detail patterns) · `< 992` sheets, tab bar, floating + · `≥ 992` drawers,
  top navigation, sidebar.

## Components

Built on react-bootstrap behaviour (its accessibility primitives stay), restyled with tokens; unused Bootstrap partials
are not imported. All live in the gallery.

| Component | Where | Notes |
|-----------|-------|-------|
| Button | `components/common/Button.js`, `.btn-*` | primary · secondary (tinted) · ghost · danger · `btn-dawn` (landing CTA only) · icon-only; 32 / 40 / 48 px (≥ 44 on touch); loading |
| Page header | `components/layout/PageHeader.js` | Back link, title (h1), purpose, actions |
| Editor surface | `components/common/EditorSurface.js` | Sheet below 992 px, drawer above; sticky footer: Cancel left, primary right |
| More options | `components/common/MoreOptions.js` | Optional fields collapsed; remembered per user; summary of what's hidden |
| Field help | `components/common/FieldHelp.js` | "More about this field" + "Learn more" to the help centre |
| Chip | `components/common/Chip.js` | neutral · value (dot) · status (icon + text) · count |
| Notice / banner | `components/common/Notice.js` | info · success · warning · danger; inline or page banner |
| Toast, confirm | `components/feedback/FeedbackProvider.js` | Undo instead of "are you sure" where possible |
| Progress | `components/progress/` | `ProgressRing` (today, Dawn) · `TargetBar` (min / target / stretch) · `ScoreDial` (Sync) |
| Loader, skeleton | `components/common/Loader.js`, `Skeleton.js` | Orbit loader; still under reduced motion |
| Empty state, illustration | `components/common/EmptyState.js`, `src/illustrations/` | Core-and-orbit line art, one Dawn accent, forced-colours safe |
| Icons | `components/common/Icon.js`, `src/icons/` | Lucide + the CoreSync domain set (value, goal, action, today…), `currentColor` |
| Tip | `src/hints/` | See [Tips](#tips) |

## Progressive disclosure and defaults

- Editors show what's needed now; the rest waits under **More options** (value: colour and importance; goal:
  importance and deadline; action: reminder and calendar). The toggle is full width, 44 px tall and says what's inside.
- The goal's targets are on the same form: **Minimum** always, Target and Stretch on request or when filled.
- Defaults let the first save work with one typed field: importance 3, reminders off, a new action at the next full
  hour, a new value takes the first unused palette colour.
- New accounts see no report insight before their first check-in or in the first 7 days after onboarding.

## Voice

- **Plain words, second person, short sentences.** "Check your inbox", not "The user should verify their mailbox".
- **Verbs on buttons:** "Add a value", "Save", "Log in", "Show all tips again". Never `OK`, `Submit`, `Yes` / `No`.
  A dialog's confirm button repeats the action it confirms ("Remove", "Turn off", "Reload").
- **Encouraging, never guilt.** Skipping is honest and fine: "Skipped: Morning run", "Not checked in yet",
  "Can't do one today? Skip it". Not "Missed!", "Failed", "You broke your streak".
- **Errors say what happened and what to do:** "This value still has goals. Move or delete them first." A status code
  may appear in brackets, never as the only text.
- **Empty states** say what the list is for in one sentence and offer the one action that fills it.
- **One idea per tip** (see [Tips](#tips)): title ≤ 40 characters, body ≤ 140.
- Sentence case everywhere, including buttons, tabs and navigation.

## Glossary

Use these words, in this sense, in every screen, email and help page. Russian and Spanish use one term per concept
too (right-hand columns).

| Term (en) | Meaning | Avoid | es | ru |
|-----------|---------|-------|----|----|
| **value** | Something that matters to you (Health, Family…), with an importance from 1 to 5 | principle, category | valor | ценность |
| **goal** | A concrete outcome under a value, optionally with a deadline and sub-goals | objective, aim, target (as a noun for the goal) | meta | цель |
| **target levels** | A goal's three levels: **Minimum** (the floor), **Target** (the plan), **Stretch** (a great week) | low / mid / high | Mínimo · Esperado · Máximo | Минимум · Норма · Максимум |
| **action** | Something you do for a goal, once or on a schedule | habit, task, to-do (except naming other apps: "Loop Habit Tracker") | acción | действие |
| **check-in** | Marking an action **Done** or **Skipped** for a day | log, tick, missed | registro | отметка |
| **report** | The weekly view of how your effort lines up with what matters | dashboard, stats | informe | отчёт |
| **alignment** | The report's 0–100 score: how well effort matches importance | sync score, match | Equilibrio | Баланс |
| **log in** (verb), **login** (noun) | Getting into your account | sign in, sign-in | iniciar sesión | войти, вход |
| **tip** | A short contextual hint that appears once | hint (in copy), tutorial | consejo | подсказка |

## Tips

Contextual tips (`src/hints/`) are short, rare, dismissible for good and can be turned off.

- **Catalogue:** one registry (`src/hints/registry.js`, ≤ 8 entries) with anchor, trigger, retire event and optional
  help page; the backend accepts only the same ids (`backend/src/util/ui_hints.py`, a test keeps them equal).
- **Budget:** one tip per screen, two per session; none in the first 2 s after navigating, under a dialog or sheet, or
  while a banner is showing (the email-confirm line is a status line and doesn't block tips). Ignored for 3 sessions →
  retired.
- **Retire by doing:** the screen calls `done(id)` when the user does the thing the tip explains.
- **Dismissal:** "Got it" (or Esc) is stored on the account; "Turn off tips" stops all; Settings › Appearance has the
  switch and "Show all tips again".
- **Copy:** title ≤ 40, body ≤ 140 characters, en / es / ru; checked at 375 px in en-XA, ru and es.
- **Accessible:** rendered right after its anchor, `role="note"` labelled by its title, reachable with Tab, never
  takes focus.
- **Banners** share one slot, in priority order: email confirm · survey · weekly review · insight · install. Account
  problems (bounced email, offline, staff MFA) are critical and always show.

## Themes and viewports

Every change is checked on Daylight and Night (plus a forced-colours spot check), at 375 / 768 / 1280 px (plus 320 px
reflow and 200 % zoom on core screens), with touch, mouse and keyboard, in en / ru / es / en-XA. Hover effects only
under `@media (hover: hover)`; `env(safe-area-inset-*)` on full-bleed elements; `theme-color` follows the theme.

## Guards and budgets

| Guard | Command / file |
|-------|----------------|
| No raw hex, no primitive ramps, no raw radius / shadow / duration, no `!important` outside the global sheets | `npm run lint:css` (`.stylelintrc.cjs`) |
| `!important` count capped in `base.css`, `vendor.css`, `utilities.css` | `src/__tests__/util/cssGuards.test.js` |
| Contrast of every text pair, both themes | `npm run check:contrast` (`src/styles/contrast.js`) |
| CSS ≤ 37 KB gzip, fonts ≤ 120 KB per page, initial JS ≤ 250 KB gzip | `npm run build` (`scripts/check-budget.mjs`) |
| Visual snapshots (screens, gallery, hero) in en / es / ru × 375 / 768 / 1280 × both themes | `npm run test:visual` |
| No overflow at 375 px in en-XA / ru / es, tips included | `npm run test:layout` |
| axe on screens and dialogs | `src/__tests__/routes/axeFull.test.js`, E2E `expectNoA11yViolations` |
| Voice rules (no OK / Submit, "log in") | `src/__tests__/locales/voice.test.js` |
| Every app page has a `PageHeader` | `src/__tests__/components/pageHeader.test.js` |
| No landing-template class names | `src/__tests__/components/templateLeftovers.test.js` |
| Lighthouse ≥ 0.90 performance, ≥ 0.95 accessibility on public pages | `npm run lighthouse` |
