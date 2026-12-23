# 4. UI/UX and accessibility plan

**Status:** implemented · [tracker](Decomposition-internal/PROGRESS.md)

The text below is the original plan. "Today" and "current" describe the app before it was implemented.

> **Third-party services policy:** in-house and self-hosted open-source options are the default in this plan. Paid, free-tier or cloud services mentioned here are **last-resort alternatives only**: there's no need to implement them without the author's explicit consent. (Exceptions: the deployment platform choice in plan 0 §5, and Stripe for payments.)

## 4.1 How the "canvas" works today

- **Values view**: 150 × 130 px cards positioned absolutely (`left/top`) by `calculateNodeCoordinates` in a JS-computed grid. It isn't a real canvas: no dragging, no connections, no zoom. Layout breaks with browser zoom, long titles or translations, and uses space poorly on wide screens.
- **Goals view**: an accordion of goal cards, with child goals nested inside collapsibles. Actions live in **modals opened from modals** (Actions list → Action editor).
- **Navigation**: one page with no URLs. The breadcrumb and an "Actions…" dropdown are the only way around. The browser back button leaves the app; nothing can be bookmarked or shared.
- **Primary actions hidden**: adding a value or goal is behind the "Actions…" menu; edit/delete/achieve are 16 px hover icons.
- **Report**: a full-screen modal.
- **Landing page**: a BootstrapMade template (AOS animations, `bootstrap.bundle` from `/public/js`) mixed into the app shell.
- **Feedback**: `window.alert`/`confirm` for deletes and errors; no undo; no toasts.

### Does the canvas metaphor make sense?
The domain is a **tree** (Value → Goal → Sub-goal → Action), and users mostly do three things: *see what's due today*, *update or check off*, *occasionally plan*. A free-form canvas adds little for those tasks and hurts mobile. **Recommendation:** replace the canvas with a **responsive list/detail design**, and keep an optional **Map view** (visual tree, desktop only, read-only at first) for the "big picture" moment that the canvas was meant to give.

## 4.2 Target information architecture

```
/                       Landing (marketing; can later move to a separate static site)
/app                    Today        ← default after login
/app/values             Values grid (cards) + "Add value"
/app/values/:valueId    Value detail: goals tree, value stats, suggestions
/app/goals/:goalId      Goal detail: targets ladder, actions, check-in history
/app/map                Map view (desktop, optional)
/app/report[/:id]       Report and history (plan 2)
/app/community/...      Social (plan 6)
/settings/...           Profile · Social & privacy · Account · Language
```
- **react-router v6** with lazy-loaded routes (code splitting). Back/forward work; deep links can be shared (e.g. a report snapshot to a coach).
- **Desktop**: a top header (logo, primary nav, language, bell, profile) and an optional left sidebar listing values (colour dots) for quick switching.
- **Mobile**: **bottom tab bar** (Today · Values · Report · Profile), plus a large **"+" floating button** on Values and Goal screens.

## 4.3 Key screens

1. **Today** (new, the heart of the app)
   - Due actions grouped by value colour, each with **Done ✓ / Skip** (check-ins feed the report), swipe on mobile.
   - "Due soon" goals (14 days), a streak counter, and one top insight from the report.
   - Empty state: "Nothing planned today. Plan an action for your most important value: *Health*?"
2. **Values grid**
   - CSS grid `repeat(auto-fill, minmax(220px, 1fr))` (one column on phones). Each card shows the colour bar, title, importance dots (●●●○○), goals count, this week's follow-through, and a visible "⋯" menu (Edit · Delete · Change colour). A card tap opens the detail.
   - Drag to reorder (by importance) on desktop with a keyboard alternative (move up/down menu items).
3. **Value detail**: goal list as an indented tree (sub-goals collapsible), status chips (On track / Overdue / Achieved), filter (hide achieved), "Add goal" with **suggestions** (plan 3).
4. **Goal detail**
   - The **targets ladder**: Minimum → Target → Stretch, shown as a 3-step progress bar the user can tick ("reached minimum").
   - Actions under each level with their schedule and the last 4 weeks of check-ins.
   - Deadline with a "due in 12 days" countdown.
5. **Editors**: a **side drawer** on desktop and a **full-screen sheet** on mobile (one at a time, no stacked modals). Inline validation, a primary button that sticks to the bottom on mobile, and help text as an expandable "?".
6. **Onboarding wizard** (first login): intro (30 s) → pick 3–5 values (catalogue chips) → rate importance (sliders) → pick a goal per value (suggestions) → accept suggested actions → land on Today with a celebration. Skippable and resumable.

## 4.4 Interaction and visual design

- **Visible primary actions**; icon-only buttons always carry a text label or tooltip and are at least **44 × 44 px** (WCAG 2.5.8 target size).
- **No hover-only UI** (touch devices can't hover).
- Replace `alert`/`confirm` with **toasts** and **in-app confirm dialogs**. Deletes are **soft deletes with "Undo" for 10 s** (archive instead of hard delete; plan: `archived_at` on values and goals).
- **Optimistic updates** with rollback on error; **skeleton loaders** instead of full-screen spinners.
- **Design tokens** (CSS variables) for colour, spacing and type; keep Bootstrap 5 but drop the template CSS overrides that fight it; one icon set (Bootstrap Icons).
- Value colours: keep the user's choice but pair it with the computed contrast text colour. Offer a curated palette of 12 accessible colours plus a custom hex input.
- **Dark mode** (later) via the tokens and `prefers-color-scheme`.
- **Motion**: AOS animations only on the landing page, disabled under `prefers-reduced-motion`.
- **Performance budget**: initial JS ≤ 250 kB gzip; routes lazy; images optimised (WebP); Lighthouse ≥ 90 on mobile.
- **PWA**: manifest + service worker (app shell cache, offline read-only Today), install prompt; **Web Push** for reminders, which pairs with the reminder worker (plan 0 §3 gap 2).

## 4.5 Accessibility audit (current state)

The earlier FE-16 work added dialog semantics, Escape/focus trap, keyboard-operable icons, labels and a real bell button. Remaining issues:

| # | Issue | WCAG 2.2 | Fix |
|---|-------|----------|-----|
| 1 | Status by colour only (report score colours, value colours as meaning) | 1.4.1 | Add icon + text to every status; patterns in charts |
| 2 | Focus indicators removed or invisible in places (template CSS, `.lnk`, icon buttons on coloured cards) | 2.4.7 / 2.4.11 | Global `:focus-visible` outline (3 px, contrasting), tested on value colours |
| 3 | Small targets: 16 px icons on cards and goal rows | 2.5.8 | 44 px hit area (padding) or real buttons |
| 4 | Transparent header: white text on hero imagery, contrast not guaranteed | 1.4.3 | Darker overlay / solid header after scroll; check 4.5:1 |
| 5 | Placeholder-as-label inputs (some editors), help text not linked | 1.3.1 / 3.3.2 | Visible `<label>` everywhere; `aria-describedby` for help and error text |
| 6 | Error messages not announced consistently; validation only on submit | 4.1.3 | `role="alert"` / live region; field-level errors with `aria-invalid` |
| 7 | Date picker popovers and colour picker: the colour picker has no text input | 2.1.1 | Add a hex text input; make the date fields real `<input type="date">` on mobile, or keyboard-tested day picker |
| 8 | Typeahead (catalogue) announcements | 4.1.2 | react-bootstrap-typeahead ARIA check, or switch to a combobox following the ARIA APG pattern |
| 9 | No skip link; landmarks partial (no `<main>` around the app) | 2.4.1 / 1.3.1 | "Skip to content", `<main>`, `<nav>` labels |
| 10 | Heading hierarchy inconsistent (h1 only on the landing; modals use h4 titles) | 1.3.1 | One h1 per route, ordered h2/h3 |
| 11 | Page title doesn't change (single page) | 2.4.2 | Per-route `document.title` (localized) |
| 12 | Animations (AOS) ignore reduced motion | 2.3.3 | Respect `prefers-reduced-motion` |
| 13 | `lang` attribute fixed to `en` | 3.1.1 / 3.1.2 | Set per locale (plan 1) |
| 14 | Reflow at 320 px / 400 % zoom breaks with absolute cards | 1.4.10 | The new responsive grid fixes it |
| 15 | Drag-and-drop (planned) | 2.5.7 | Always offer a non-drag alternative |
| 16 | Google sign-in and reCAPTCHA v2 widgets | — | reCAPTCHA v2 is hard for many users. Replace it with **in-house bot protection**: a honeypot field, a minimum fill time, rate limits and email verification, plus a self-hosted proof-of-work challenge (**ALTCHA**: open source, accessible, no third-party requests). Third-party CAPTCHAs (reCAPTCHA v3, Cloudflare Turnstile) only as a last resort with the author's consent |

**Target: WCAG 2.2 AA.** Tooling and process:
- `eslint-plugin-jsx-a11y` at "strict" (beyond the react-app subset).
- **`vitest-axe`** assertions in component tests, plus **Playwright + `@axe-core/playwright`** on every route in CI (fails on serious or critical violations).
- Manual checklist per release: keyboard-only walkthrough, VoiceOver (iOS/macOS) and NVDA (Windows), 200 %/400 % zoom, reduced motion, high-contrast mode.
- An accessibility statement page with a feedback contact.

## 4.6 Phases & estimates

| Phase | Scope | Est. |
|-------|-------|------|
| 1 | Router + app shell (header, mobile tab bar, routes, titles, skip link, landmarks), toasts/confirm dialogs | 4 d |
| 2 | Values grid + value detail (tree) + goal detail (targets ladder) replacing the canvas; archive with undo | 6 d |
| 3 | Editors as drawers/sheets; inline validation; colour palette + hex input | 3 d |
| 4 | Today view with check-ins (shares the BE work with plan 2) | 3 d |
| 5 | Onboarding wizard (with plan 3 suggestions) | 3 d |
| 6 | Accessibility fixes from the audit + axe/Playwright in CI | 4 d |
| 7 | PWA + Web Push (with the reminder worker) | 4 d |
| 8 | Map view (react-flow, desktop, read-only) | 3 d (optional) |
| **Total** | | **≈ 27–30 dev-days** |

**Success metrics**: task completion time (add a goal with targets: < 60 s), mobile share of active users, week-1 retention, Lighthouse accessibility = 100 and performance ≥ 90 (mobile), zero serious axe violations.
