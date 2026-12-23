# CoreSync design system v2: "Calm core, warm dawn"

Spec for DS-04…DS-18. Builds on plan 09 (tokens, Inter, Lucide, dark mode, value palette are **already implemented**, I-09.*), but replaces the look that is still recognisably *Bootstrap default*: stock buttons, alerts, cards, form controls, Material-like blue on slate, template landing layout and a generic stock hero. Contrast ratios below were computed with the WCAG 2.2 formula (DS-04 adds them to `npm run check:contrast`).

## 0. Decisions (DS-02)

Taken by Claude on the owner's standing instruction "take your recommended approach whenever you need a decision"; **confirmed by the owner** after reviewing the live result (DS-12/14/18 sheets) and the mock-ups in [`mockups/`](mockups/) (`_sheet-desktop.jpg`, `_sheet-mobile.jpg`, `mockup.html?theme=light|dark&screen=today|values|landing`). Reversing one means editing this table and the tasks it names.

| # | Question | Decision | Why | Affects |
|---|----------|----------|-----|---------|
| D1 | Concept | **"Calm core, warm dawn"** as in §1 | Fits values-first, reflective use; mock-ups read calm in both themes | all |
| D2 | Colour ramps | **Core / Dawn / Sync / Ink as in §2.1**, semantic tokens as in §2.2 | All text pairs ≥ 4.5:1 (computed); keeps the logo's blue family | DS-04, DS-05, DS-06 |
| D3 | Display face for the landing hero | **Inter only**, no second family | Saves ≤ 25 KB of font budget and a request; Inter 650 with tight tracking reads as display in the mock-up | DS-07, DS-17 |
| D4 | Hero images | **Both CC0 sets as in `Hero-Image.md`** (L1–L5 Daylight, D1–D5 Night), random per theme (DS-25); L1 / D1 are the first images and the static fallback | Verified licences; L1/D1 tested behind the real layout | DS-16, DS-25 |
| D5 | Uppercase nav | **Removed**: sentence case everywhere, no letter-spaced caps except tiny overlines | Template leftover (DS-01 inventory §1) | DS-07, DS-14 |
| D6 | Logo | **Stays as is**; refresh deferred (DI-001) | Out of scope | — |
| D7 | Landing primary CTA colour | **Dawn fill** (the screen's single Dawn element), dark text on it | Rule "one Dawn element per screen"; the old ghost pill was the weakest element | DS-10, DS-17 |
| D8 | App header | **Surface-coloured** (white / Ink 900) with a hairline, not the dark navy bar, in both themes | Navy bar is the heaviest element on every light page (DS-01 §3) | DS-14 |
| D9 | Mobile navigation | **Bottom tab bar (Today · Values · Report · More)** + FAB for the screen's primary action, as the existing shell does; desktop keeps the top nav | Already implemented pattern; mock-up confirms reach | DS-14, DS-15 |

## 1. Concept: what the product means, and how that looks

CoreSync is **values-first planning**: what matters to you (values, weighted 1–5) → what you aim for (goals with minimum / target / stretch) → what you do today (actions, check-ins) → whether effort and importance are *in sync* (report, alignment score). It's a reflective tool you open daily for a minute, not a productivity race.

| Idea | Visual translation |
|------|--------------------|
| **Core**: stable, deep, personal values | Deep blue "Core" hue as the structural colour (headers, primary actions, focus); generous calm space; quiet surfaces |
| **Dawn**: today, energy, the logo's star, stretch | Warm "Dawn" amber-orange used *sparingly*: today's progress, streaks, stretch level, the single highlight per screen |
| **Sync**: effort aligned with importance | "Sync" teal for alignment (report score, "in balance" states), concentric-ring motif (core dot + orbit) in illustrations, loaders and the score dial |
| **Personal**: every value has the user's colour | Value colour as an identity stripe/dot on neutral surfaces, never as a large background |
| **Kind, not gamified** | No confetti walls, no red badges for "missed"; neutral wording for skipped days; success is calm (tick + short message) |

**Personality:** calm · clear · encouraging · grounded. **Not:** corporate dashboard, fitness-app neon, playful cartoon.

**Signature elements** (make it recognisably CoreSync, not "a Bootstrap app"):
1. **Core-and-orbit motif**: a dot with one or two thin rings; used in the alignment score dial, empty-state art, loader and section dividers on the landing page.
2. **Value stripe**: 4 px left stripe in the value's colour on cards, rows, chips; the same colour as a small dot in lists and charts.
3. **Dawn highlight**: only one warm element per screen (today's progress ring, the stretch target, the main call to action on the landing page).
4. **Soft geometry**: 12 px card radius, 10 px controls, pill chips; 1 px hairlines instead of heavy shadows; elevation by surface tone.
5. **Typographic hierarchy over colour**: large calm headings, muted secondary text, colour reserved for meaning.

## 2. Colour

### 2.1 Primitive ramps (`--cs-<ramp>-<step>`, only `tokens.css` may use them)

| Step | Core (blue) | Dawn (amber) | Sync (teal) | Ink (neutral) |
|------|-------------|--------------|-------------|---------------|
| 50  | `#EEF5FF` | `#FFF6EB` | `#EBFBF7` | `#F6F7F9` |
| 100 | `#E9F1FE` | `#FFEACF` | `#CDF5EB` | `#EDF0F4` |
| 200 | `#C6DBFC` | `#FFD39E` | `#9DE9D8` | `#DCE1E8` |
| 300 | `#9BC1FA` | `#FFB15C` | `#5FD6C0` | `#BFC7D2` |
| 400 | `#6EA8FF` | `#F59E3B` | `#3FD0BC` | `#9AA5B6` |
| 500 | `#3B82F0` | `#E57F12` | `#14A391` | `#6B7587` |
| 600 | `#1A5FD0` | `#A84D0A` | `#0B7A6E` | `#4B5565` |
| 700 | `#144CA8` | `#8A4B06` | `#0C6159` | `#2E3747` |
| 800 | `#103B82` | `#6B3608` | `#0E4D48` | `#1C2638` |
| 900 | `#0D2D63` | `#4F2808` | `#0F3D3A` | `#141C2B` |
| 950 | `#081B3D` | `#2E1704` | `#082624` | `#0B111C` |

Status primitives: green `#167A3E` / `#4ADE80`, red `#C2302B` / `#FF7B72`, amber text `#8A4B06` on `#FFF4E0` / `#FBBF24`.

**Logo:** stays (azure `#0A94F5` + navy `#00508A`); Core 600/700 sit between them, so logo and UI read as one family. Logo azure stays *decorative only*.

### 2.2 Semantic tokens (components use only these)

| Token | Light "Daylight" | Ratio | Dark "Night" | Ratio |
|-------|------------------|-------|--------------|-------|
| `--cs-bg` (page) | Ink 50 `#F6F7F9` | — | Ink 950 `#0B111C` | — |
| `--cs-surface` (cards, dialogs) | `#FFFFFF` | — | Ink 900 `#141C2B` | — |
| `--cs-surface-2` (raised, hover, inputs in dark) | Ink 100 `#EDF0F4` | — | Ink 800 `#1C2638` | — |
| `--cs-text` | `#18202E` | 16.3 surface · 15.3 bg | `#E6EAF0` | 14.1 surface · 12.6 surface-2 |
| `--cs-text-muted` | Ink 600 `#4B5565` | 7.5 · 7.0 | Ink 400 `#9AA5B6` | 6.9 · 6.1 |
| `--cs-primary` (actions, links, focus) | Core 600 `#1A5FD0` | 5.9 surface · 5.5 bg | Core 400 `#6EA8FF` | 7.1 surface · 6.3 surface-2 |
| `--cs-on-primary` | `#FFFFFF` | 5.9 | Ink 950 `#0B111C` | 7.8 |
| `--cs-primary-hover` | Core 700 `#144CA8` | 8.0 with white | Core 300 `#9BC1FA` | — |
| `--cs-primary-subtle` (selected rows, chips) | Core 100 `#E9F1FE` (Core 700 text 7.0) | | Core 900 `#0D2D63` | |
| `--cs-dawn` (highlight fill; decorative) | Dawn 400 `#F59E3B`, dark text on it 8.7 | | Dawn 300 `#FFB15C` | 9.5 |
| `--cs-dawn-text` | Dawn 600 `#A84D0A` | 5.6 surface · 4.9 surface-2 | Dawn 300 `#FFB15C` | 9.5 |
| `--cs-sync` / `--cs-sync-text` | Sync 500 / Sync 600 `#0B7A6E` | 5.2 | Sync 400 `#3FD0BC` | 8.9 |
| `--cs-success` | `#167A3E` | 5.4 | `#4ADE80` | 9.8 |
| `--cs-danger` | `#C2302B` | 5.6 | `#FF7B72` | 6.8 |
| `--cs-warning-text` / `-bg` | `#8A4B06` on `#FFF4E0` | 6.2 | `#FBBF24` | 10.2 |
| `--cs-info` | `#2F5FB8` | 6.1 | `#8AB4FF` | 8.2 |
| `--cs-border` (dividers, decorative) | Ink 200 `#DCE1E8` | — | Ink 800 / `#263044` | — |
| `--cs-border-strong` (inputs, controls ≥ 3:1) | Ink 500 `#6B7587` | 4.65 | Ink 500 `#667185` | 3.47 surface · 3.08 surface-2 |
| `--cs-focus-ring` | 2 px surface gap + 2 px Core 500 | | 2 px bg gap + 2 px Core 400 | |

Rules:
- **Colour carries meaning, never decoration alone.** Primary = "you can act here"; Dawn = "today / your highlight"; Sync = "aligned"; status colours = state, always with icon + text (WCAG 1.4.1).
- **One Dawn element per screen.** Everything else is Core or neutral.
- **No raw hex outside `tokens.css`** (stylelint, already in place since I-09); primitives only inside `tokens.css`.
- **Dark theme is not inverted light:** surfaces get lighter as they rise (bg → surface → surface-2), shadows nearly vanish, primary flips to light blue with dark text.
- Value palette (12 swatches) and chart series keep their structure (I-09) but are re-tuned to sit with the new ramps (DS-06); same contrast rules (accent ≥ 3:1 on both surfaces).

## 3. Typography

- **Inter Variable stays** for UI (Cyrillic, already self-hosted, 90.8 KB of 120 KB font budget used).
- **Headings:** Inter at display optical size with tighter tracking (`letter-spacing: -0.015em` ≥ 24 px, weight 650) instead of a second family. A second display face (e.g. a humanist serif for the landing hero only) is an *option* the owner decides in DS-02; budget allows ≤ 25 KB more.
- **Scale (rem, 16 px base):** 0.8125 caption · 0.875 small · 1 body · 1.125 lead · 1.25 h4 · 1.5 h3 · 1.875 h2 · 2.375 h1 · 3 display (landing only). Line height 1.5 body, 1.25 headings, 1.1 display.
- **Below 640 px** the top of the scale steps down: display 3 → 2.25, h1 2.375 → 1.875, h2 1.875 → 1.5 (body and small unchanged, never below 16 px for body and inputs). Everything in `rem`, so the user's font size and 200 % zoom work.
- Body text max 68 ch; numbers `tabular-nums` in reports and scores; sentence case everywhere (no all-caps nav: the current uppercase header links go, keeping tracking-based small-caps only for tiny overlines).

## 4. Space, shape, elevation, motion

| Token | Values | Rule |
|-------|--------|------|
| Space | 4 · 8 · 12 · 16 · 24 · 32 · 48 · 64 px (`--cs-space-1…8`) | Inside components 8/12/16; between related blocks 16/24; between sections 32/48; page gutters 16 (mobile) / 24 (tablet) / 32 (desktop). Buttons side by side: 8 px (B-003); buttons in a group (segmented choice, e.g. Monthly / Yearly): 4 px, each keeps its own radius, never fused (B-098) |
| Radius | 6 (chips small, inputs inner) · 10 (buttons, inputs) · 12 (cards) · 16 (dialogs, sheets) · pill | One radius per component type, never mixed in one component |
| Border | 1 px hairline `--cs-border`; 1 px `--cs-border-strong` for inputs | Cards: hairline + no shadow by default |
| Elevation | 0 flat · 1 hover/raised (`0 1px 2px` + `0 2px 8px` at 6 %) · 2 menus/popovers · 3 dialogs | Dark theme: elevation through surface tone, shadow ≤ 30 % |
| Motion | 120 ms (state), 200 ms (enter), 280 ms (sheet/dialog); easing `cubic-bezier(.2,.8,.2,1)` | `prefers-reduced-motion`: opacity only; nothing loops except the loader |

## 5. Layout and positioning principles

1. **Every screen answers three questions top-down:** *where am I* (page title + one-line purpose) → *what's the state* (summary, progress) → *what can I do* (content and actions).
2. **One primary action per screen.** Desktop: in the page header, right-aligned next to the title; on the top-level tabs Today, Values and Community, centred under the title and purpose line (B-096). Mobile: bottom-right floating button (existing `AddFab`) or a sticky bottom bar in editors. Secondary actions are ghost buttons or live in an overflow menu (⋯).
3. **Consistent page templates** (DS-15):
   - *App page*: header (title, purpose, primary action) · optional summary strip · content; max width 1120 px.
   - *Editor* (drawer on desktop, full-screen sheet on mobile): title · fields in one column (max 640 px) · sticky footer with Cancel (left) and Save (right, primary).
   - *Settings*: left section nav (desktop) / list → detail (mobile); each section a card; autosave where it already exists, explicit Save elsewhere, never both on one page.
   - *Marketing*: full-bleed hero, then alternating 2-column sections, max width 1200 px.
4. **Alignment:** left-aligned text and labels (except the centred page headers of Today, Values and Community, B-096); numbers right-aligned in tables; icons on the 4 px grid, vertically centred with the first text line.
5. **Grid:** 4 columns (mobile) · 8 (tablet) · 12 (desktop ≥ 1024 px), 24 px gutters. Cards in the values grid: min 280 px, auto-fill.
6. **Proximity over borders:** group with space first, then a hairline, then a card. No card inside a card.
7. **Destructive actions** never in the primary position; they sit at the end, in danger style, and use undo (I-04.06) rather than "are you sure" where possible.
8. **Touch:** targets ≥ 44 × 44 px, 8 px apart; bottom tab bar on mobile stays.
9. **Density:** comfortable by default (list rows ≥ 48 px); no compact mode until users ask.
10. **Empty states** are part of the layout: illustration (≤ 120 px), one sentence what this is for, one primary button that creates the first item.

## 6. Components (DS-09…DS-14)

Own look on top of react-bootstrap behaviour (keep its accessibility primitives; restyle via Sass variables + CSS Modules; drop unused Bootstrap partials to stay in budget).

| Component | Variants / states | Notes |
|-----------|-------------------|-------|
| Button | primary · secondary (tinted Core 100 / Core 900) · ghost · danger · icon-only; sm 32 / md 40 / lg 48 px; loading, disabled | No outline-primary; icon + label; disabled uses opacity .5 and `aria-disabled` when it should stay focusable |
| Link | inline (underlined), nav (no underline, active indicator), standalone ("Learn more →") | Underline offset 3 px |
| Text field, textarea, select, combobox, date | 40 px, radius 10, label above, help below, error with icon | Filled-subtle in dark (surface-2) |
| Checkbox, radio, switch | 20 px boxes, 36 × 20 switch | Switch only for instant settings |
| Card | default (hairline), interactive (hover elevation 1), selected (Core ring) | Value stripe variant |
| Chip / badge | neutral, value (dot + name), status (icon + text), count | Pill |
| Alert / banner | info, success, warning, danger; inline (in content) and page banner (top, dismissible) | Soft tinted background, icon, title optional |
| Toast | as I-04.04, restyled | Bottom-centre mobile, bottom-left desktop |
| Dialog, drawer, sheet | as I-04.11, restyled; 16 px radius | Footer layout fixed (Cancel left, primary right) |
| Menu, popover, tooltip | elevation 2, 10 px radius | Tooltips never hold essential info |
| Tabs, segmented control | underline tabs (pages), segmented (filters ≤ 4) | Segmented: `.btn-group` of sm buttons, selected = primary, others secondary, 4 px apart, each with its own radius (B-098) |
| Progress | ring (today), bar (goal targets min/target/stretch with Dawn for stretch), score dial (Sync) | Core-and-orbit motif |
| Hint (new, DS-20) | contextual tip callout, inline tip | See `UX-Hints.md` |
| Empty state, skeleton | as existing, restyled | |

## 7. Imagery, icons, illustration

- **Icons:** Lucide + custom set (I-09) stay; stroke 1.75, `currentColor`; icon colour = text colour unless the icon *is* the status.
- **Illustrations:** line art on the same stroke, Core + one Dawn accent, built from the core-and-orbit motif; theme via CSS variables (DS-18).
- **Photography:** only on marketing pages (hero, maybe one "about" image). Calm, natural, wide horizon, room for text on the left, no recognisable faces (or small silhouettes only), cool blue base with a warm light source (matches Core + Dawn). Two rotation sets, 5 for Daylight (bright, light scrim, dark text) and 5 for Night (dark, dark scrim, light text), picked at random per session (DS-25). See `Hero-Image.md`.

## 8. Voice (for DS-22)

Plain words, second person, short sentences. Verbs on buttons ("Add value", "Save goal", not "Submit"/"OK"). Encouraging, never guilt ("Skipped today, that's fine" rather than "Missed!"). One idea per hint. Consistent nouns: *value, goal, target (minimum / target / stretch), action, check-in, report*.

## 9. Budgets and guards (unchanged limits)

App CSS ≤ 35 KB gzip (**currently at the limit, 0.00 KB headroom; DS-03 frees room first**), fonts ≤ 120 KB per page, hero ≤ 60 KB (mobile AVIF) / 180 KB (desktop AVIF), each illustration ≤ 5 KB. Contrast check covers every text pair in both themes; visual snapshots of the component gallery in both themes guard regressions.

## 10. Themes and viewports: the matrix every task is checked on

| Axis | Values | How it's checked |
|------|--------|------------------|
| **Theme** | Daylight (light) · Night (dark) · System follows the OS · forced-colours spot check | Contrast check on both token sets; visual snapshots per theme; no component may define a colour for one theme only |
| **Viewport** | **375** (phone) · **768** (tablet) · **1280** (desktop); plus **320** reflow and **200 % zoom** on core screens | Visual suite projects (`playwright.visual.config.js`: today 375 + 1280, DS-09 adds 768); layout test for overflow |
| **Input** | Touch (coarse pointer) · mouse/trackpad · keyboard | Targets ≥ 44 px on touch; hover effects only under `@media (hover: hover)`, never the only way to reach an action; full keyboard path |
| **Language** | en · ru · es · en-XA (pseudo, longest) | Existing overflow test at 375 px |

Breakpoints: `< 640` phone · `640–1023` tablet · `≥ 1024` desktop (12-column grid). Mobile specifics that every component task considers: bottom tab bar and FAB never cover content, toasts or tips; `env(safe-area-inset-*)` on full-bleed elements; editors as full-screen sheets with a sticky footer above the on-screen keyboard; inputs ≥ 16 px; `theme-color` meta matches the active theme (browser bar, installed PWA).

Dark-theme specifics: elevation by surface tone (bg → surface → surface-2 → overlay), shadows faint; no pure black (`#000`) or pure white text on large areas; tinted backgrounds (alerts, chips, selected rows) defined per theme, not as transparent overlays; images and illustrations checked on Night surfaces (hero may get a darker grade).
