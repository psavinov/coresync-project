# 9. Graphics & style components plan: icons, typography, CSS, Bootstrap, colour

**Status:** implemented · [tracker](Decomposition-internal/PROGRESS.md) · continued in [Design](Design/README.md)

The text below is the original plan. "Today" and "current" describe the app before it was implemented.

## 9.1 What's there today

| Area | Current state | Problems |
|------|---------------|----------|
| **Bootstrap** | **v5.3.3**: a static `public/css/bootstrap.min.css` (233 KB) linked from `index.html`, plus `public/js/bootstrap.bundle.min.js` (81 KB) loaded globally; React components come from **react-bootstrap 2.10** | Not managed by npm (no version pinning, no cache-busting hash, no tree-shaking). The global Bootstrap JS runs its own `data-bs-*` handlers **in parallel with react-bootstrap**, a source of double toggles and focus bugs. The full CSS ships even though only ~15 components are used |
| **Template CSS** | `public/css/style.css` (1,167 lines) from a BootstrapMade-style landing template + `index.css` (352 lines) of app styles; `aos.css` 29 KB + `aos.js` + template `main.js` for landing animations | Global element selectors (`p {margin:0 0 30px}`, `h1–h6 {font-family: Poppins}`) leak into the app; **27 `!important`**; colours hard-coded (`#2dc997` ×28, `#fff` ×38, `#666` …); `span.lnk:focus {outline: none}` **removes focus indicators**; landing-only code is loaded on every app screen |
| **Fonts** | CSS asks for **"Open Sans"** (body) and **"Poppins"** (headings, buttons) | **Neither font is ever loaded** (no `@font-face`, no font link), so everything falls back to the OS default sans-serif and looks different on every OS. Poppins also has **no Cyrillic**, so Russian (plan 1) would fall back anyway |
| **Icons** | **Bootstrap Icons 1.11.3 as an icon font** (86 KB CSS + woff2), **36 icons** used (`bi-heart-fill`, `bi-flag-fill`, `bi-calendar-plus`, `bi-node-plus`, …) | The whole 2,000-icon font loads for 36 glyphs; icon fonts are weak for accessibility (glyphs read as text, invisible in high-contrast/forced-colours mode, blank squares if the font fails); no domain-specific icons (value, goal, targets, alignment are generic heart/flag/calendar); mixed fill/outline styles |
| **Logo / brand** | `new_logo.png`, `new_logo_2.png` (white/grey version in the header) and docs logos: **azure figure reaching a star (#0A94F5) + navy squared wordmark "CORESYNC" (#00508A)** | **The UI accent is the template's mint green `#2dc997`, unrelated to the blue brand.** PNG logos (blurry on high-DPI, no dark-mode variant, ~15 KB); favicon is the default CRA icon |
| **Images** | `hero-bg.jpg` 116 KB, `call-to-action-bg.jpg` 315 KB, `about-img_2.jpg` | Stock photos, not optimised (no WebP/AVIF, no responsive sizes) |
| **Value colours** | Free hex picker (`react-colorful`), text colour from `getContrastColor()` (luminance > 0.5 → black) | The 0.5 threshold is wrong: the WCAG crossover is ≈ 0.18. Mid-tones (coral, teal, emerald) get **white text at 3.4–3.7:1, failing AA**. Arbitrary user colours can be unreadable as card backgrounds |

### Contrast of the current palette (WCAG 2.2, normal text needs 4.5:1)

| Pair | Ratio | Result |
|------|-------|--------|
| Accent `#2dc997` text/links on white | **2.12** | ❌ fails (links, active nav, buttons) |
| White text on `#2dc997` buttons | **2.12** | ❌ fails |
| `#18d26e` (success in template) on white | 2.00 | ❌ |
| Body text `#666666` on white | 5.74 | ✔ (but low-contrast feel; prefer ≥ 7) |
| Bootstrap primary `#0d6efd` on white | 4.50 | ✔ borderline |
| Logo azure `#0A94F5` on white | 3.20 | ❌ for text (fine for large graphics) |
| Logo navy `#00508A` on white | 8.35 | ✔ |

**Verdict:** the palette is neither on-brand nor accessible. The fix is cheap (tokens) and visible on every screen.

## 9.2 Should we upgrade Bootstrap?

- **We're already on the latest major (5.3).** No migration is needed. Move to the **latest 5.3.x patch via npm** and stop serving the static copy.
- **Bootstrap 6** is in development (as of late 2026 not yet a stable release we should depend on). It brings breaking changes (CSS cascade layers, Sass module system, removals), and react-bootstrap needs time to follow. Re-evaluate when **Bootstrap 6 *and* a matching react-bootstrap** are stable. The token approach below makes that migration small.
- **Switching frameworks** (Tailwind, Radix/shadcn, MUI) isn't worth it now: react-bootstrap already covers our components and accessibility primitives; the problem is the template CSS on top, not Bootstrap.

**Changes:**
1. `npm i bootstrap@5.3.x` and import **Sass** in `src/styles/main.scss` with only the used parts (`reboot, type, grid, utilities, buttons, forms, dropdown, modal/offcanvas, nav, card, alert, badge, spinner, tooltip/popover, toasts`). Expected CSS: **~25 KB gzip instead of ~32 KB + template**.
2. **Remove** `bootstrap.bundle.min.js` from `index.html` (react-bootstrap provides the behaviour) and the static `public/css/bootstrap*.css`.
3. Brand via **Sass variables + CSS custom properties** (`$primary`, `$font-family-base`, `$border-radius`, `$enable-shadows`), with Bootstrap 5.3 **colour modes** (`data-bs-theme="light|dark"`) for dark mode.
4. Landing animations: replace AOS (29 KB CSS + JS) with ~20 lines of CSS (`@keyframes` + `IntersectionObserver`) that respect `prefers-reduced-motion`. Delete the template `main.js`.

## 9.3 Colour system (on-brand, accessible)

### Brand and UI tokens (derived from the logo)

| Token | Hex | On white | Use |
|-------|-----|----------|-----|
| `--cs-brand-azure` | `#0A94F5` | 3.20 | **Decorative only**: logo, illustrations, large icons, focus glow |
| `--cs-primary` (600) | `#1565C0` | **5.75** | Buttons, links, active nav (white text on it: 5.75 ✔) |
| `--cs-primary-hover` (700) | `#0D4F9E` | 7.99 | Hover/pressed |
| `--cs-navy` | `#00508A` | 8.35 | Headings accent, header background (white text 8.35 ✔) |
| `--cs-accent` (star) | `#F59E0B` | 2.15 | **Decorative**: achievement star, streak flame, highlights (with dark text `#1E293B`: 6.81 ✔) |
| `--cs-accent-text` | `#B45309` | 5.02 | Accent text/links on white |
| `--cs-success` | `#15803D` | 5.02 | Achieved, aligned |
| `--cs-warning-text` | `#92400E` | 7.09 | Needs attention (text); background tint `#FEF3C7` |
| `--cs-danger` | `#C62828` | 5.62 | Overdue, destructive |
| `--cs-info` | `#0F766E` | 5.47 | Informational |
| `--cs-text` | `#1E293B` | 14.6 | Body text (replaces `#666`) |
| `--cs-text-muted` | `#475569` | 7.58 | Secondary text, helper text |
| `--cs-border` | `#CBD5E1` | 1.48 | Decorative dividers only |
| `--cs-border-strong` | `#64748B` | 4.76 | Form-control borders and other UI component boundaries (WCAG 1.4.11 needs ≥ 3:1; `#94A3B8` would be only 2.56) |
| `--cs-bg` / `--cs-surface` | `#F8FAFC` / `#FFFFFF` | — | Page / cards |
| `--cs-focus` | `0 0 0 3px #0A94F5` + 1 px white inner ring | — | `:focus-visible` everywhere (≥ 3:1 against both light and coloured cards) |

**Dark theme**: full token table and switching behaviour in §9.7.
Status always uses **icon + text + colour** (plan 4, WCAG 1.4.1).

### Curated value palette (12 colours)

Each colour gets the text colour with the **higher contrast** ratio, not a 0.5 luminance threshold:

| Name | Hex | Text | Ratio |
|------|-----|------|-------|
| Coral | `#E5533D` | dark `#111827` | 4.76 ✔ |
| Amber | `#F2A900` | dark | 8.83 ✔ |
| Sun | `#FFD166` | dark | 12.3 ✔ |
| Lime | `#8BC34A` | dark | 8.45 ✔ |
| Emerald | `#1F9D6B` | dark | 5.15 ✔ |
| Teal | `#0E9AA7` | dark | 5.24 ✔ |
| Sky | `#38A3FF` | dark | 6.63 ✔ |
| Azure (brand) | `#1565C0` | white | 5.75 ✔ |
| Indigo | `#4F46E5` | white | 6.29 ✔ |
| Violet | `#8E44AD` | white | 5.87 ✔ |
| Raspberry | `#C2185B` | white | 5.87 ✔ |
| Slate | `#64748B` | white | 4.76 ✔ |

- The picker shows these 12 swatches first, with "Custom colour" as a hex input plus picker below. For custom colours, show a live "Aa" preview and a warning if neither text colour reaches 4.5:1 (suggest the nearest palette colour).
- Fix `getContrastColor()`: compute both ratios (`(L1+0.05)/(L2+0.05)`) and pick the larger. Add unit tests for the 12 swatches.
- Value colour is used as an **accent stripe / dot** on cards, not a full background, in the new UI (plan 4). That keeps text on neutral surfaces and readable whatever colour is chosen.

## 9.4 Typography

- **One variable font family with Latin-Extended and Cyrillic**, self-hosted. Recommended: **Inter Variable** (`@fontsource-variable/inter`, ~95 KB woff2 for Latin+Cyrillic subsets, tabular numbers for scores, excellent hinting). Alternative with more personality for headings: **Manrope** (also Cyrillic).
- **Self-host, no Google Fonts CDN**: GDPR (EU courts have ruled CDN font loading leaks IP addresses), plus performance (`font-display: swap`, preload of the regular weight).
- The **wordmark stays as artwork** (the squared "CORESYNC" logotype). Don't use a display font in the UI.
- **Type scale** (rem, 16 px base, 1.25 ratio): 0.875 (small) · 1 (body) · 1.125 · 1.25 · 1.5 · 1.875 · 2.25 (h1). Line-height 1.5 body / 1.2 headings; max line length ~70 ch; weights 400/500/600/700 only.
- Numbers in reports: `font-variant-numeric: tabular-nums`.

## 9.5 Icons: SVG, tree-shaken, with a small custom domain set

### Base set
Replace the Bootstrap Icons **font** with **SVG React components**, choosing one option:
- **(Recommended) Lucide** (`lucide-react`, ISC licence): 1,500+ consistent outline icons on a 24 px grid with 2 px rounded strokes, **tree-shaken** (only imported icons ship, ~0.5 KB each), and `aria-hidden` by default with a `title` prop for meaningful icons.
- Or keep the Bootstrap look using **bootstrap-icons as individual SVGs** (`bootstrap-icons/icons/*.svg` via `vite-plugin-svgr`).

Wrap it in an `<Icon name="…" label?="…" size="sm|md|lg" />` component. It's decorative by default; with a `label` it renders `role="img"` + `<title>`. Sizes are 16/20/24 px, with `currentColor` so icons follow text and theme.

Mapping of current usage (36 → ~25 Lucide icons): `bi-heart-fill → Heart` (or the custom Value icon), `bi-flag-fill → Flag`, `bi-calendar-plus → CalendarPlus`, `bi-bell-fill → Bell`, `bi-trash-fill → Trash2`, `bi-pencil-fill → Pencil`, `bi-check-circle-fill → CircleCheck`, `bi-pause-circle-fill → PauseCircle`, `bi-bell-slash-fill → BellOff`, `bi-gear-fill → Settings`, `bi-person-circle → CircleUser`, `bi-door-open-fill → LogOut`, `bi-file-richtext → FileText`, `bi-filetype-pdf → FileDown`, `bi-node-plus → GitBranchPlus`, `bi-geo-alt → MapPin`, `bi-question-circle → HelpCircle`, `bi-exclamation-triangle → TriangleAlert`, `bi-list/bi-x → Menu/X`, `bi-emoji-frown/smile` → drop (use status icons) …

### Custom CoreSync icons (reflect the idea)
A small set drawn on the same 24 px grid, 1.75–2 px stroke, round caps and joins, `currentColor`. They need to look native next to Lucide. Proposed glyphs (sketches, final art by a designer):

| Concept | Idea | Sketch (SVG) |
|---------|------|--------------|
| **Value** | A heart with a "core" dot (what matters at your core) | `<path d="M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10z"/><circle cx="12" cy="10.5" r="1.6" fill="currentColor" stroke="none"/>` |
| **Goal** | An arrow landing in a target | `<circle cx="11" cy="13" r="7"/><circle cx="11" cy="13" r="3"/><path d="M11 13l8-8M15 5h4v4"/>` |
| **Sub-goal** | A small goal branching from a larger one | `<circle cx="7" cy="7" r="3"/><circle cx="17" cy="17" r="3"/><path d="M7 10v2a5 5 0 0 0 5 5h2"/>` |
| **Targets ladder** (min / target / stretch) | Three ascending steps, filled up to the reached level | `<path d="M4 20h4v-5H4zM10 20h4v-9h-4zM16 20h4V5h-4z"/>` (add `fill="currentColor"` per reached step) |
| **Action** | A rounded checkbox with a forward tick | `<rect x="4" y="4" width="16" height="16" rx="4"/><path d="M8.5 12.5l2.5 2.5 4.5-5"/>` |
| **Alignment / "Sync"** (report score) | Two arcs syncing around a core dot (echoes the name) | `<path d="M19.5 9A8 8 0 0 0 5.6 6.6M4.5 15a8 8 0 0 0 13.9 2.4"/><path d="M5 3v4h4M19 21v-4h-4"/><circle cx="12" cy="12" r="2" fill="currentColor" stroke="none"/>` |
| **Stretch / achievement** | The logo's star (4-point, slightly tilted) | `<path d="M12 3l2.2 6.8L21 12l-6.8 2.2L12 21l-2.2-6.8L3 12l6.8-2.2z"/>` |
| **Streak** | A flame with a check | `<path d="M12 21a6 6 0 0 0 6-6c0-4-3-6-4-10-1 2-3 3-4 5-1-1-1.5-2-1.5-3C6 9 6 12 6 15a6 6 0 0 0 6 6z"/><path d="M9.5 15.5l1.8 1.8 3.2-3.6"/>` |
| **Today** | A sun rising over a horizon | `<path d="M3 18h18M7 18a5 5 0 0 1 10 0M12 7V4M5.6 10.6 3.5 8.5M18.4 10.6l2.1-2.1"/>` |
| **Community / match** | Two people linked by a shared star | `<circle cx="7" cy="8" r="3"/><circle cx="17" cy="8" r="3"/><path d="M2.5 20a4.5 4.5 0 0 1 9 0M12.5 20a4.5 4.5 0 0 1 9 0"/><path d="M12 12.5l.7 1.5 1.6.3-1.2 1.1.3 1.6-1.4-.8-1.4.8.3-1.6-1.2-1.1 1.6-.3z" fill="currentColor" stroke="none"/>` |

All are wrapped as `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">…</svg>` and live in `src/icons/` as React components, with a Storybook/Ladle page showing them next to Lucide icons at 16/20/24 px in light and dark themes.

**Value category glyphs** (for the plan 3 catalogue): relationships (two hearts), health (pulse line), growth (sprout), career (briefcase/arrow up), finance (coin stack), community (hands/circle of dots), spirit (lotus/sparkle), fun (confetti). Use Lucide where a good match exists (`HeartHandshake`, `Activity`, `Sprout`, `Briefcase`, `Coins`, `Users`, `Sparkles`, `PartyPopper`) to minimise custom work.

### Logo and brand assets
- Vectorise the logo: **`logo.svg`** (azure + navy), **`logo-mono.svg`** (`currentColor`, used in the header on dark/hero backgrounds and in dark mode), **`mark.svg`** (figure + star only, for the favicon, app icon and avatars).
- **Favicon/PWA**: `favicon.svg` (with a `prefers-color-scheme` media query inside), `apple-touch-icon.png` 180 px, `icon-192/512.png` and maskable variants. This replaces the CRA defaults in `public/`.
- Empty-state **illustrations** (Today, no values, no goals, report empty, community): simple line art using the custom icon strokes plus brand azure and amber accents, as SVGs (< 5 KB each, colours from CSS variables so they theme automatically).
- Photos: convert to **AVIF/WebP** with `srcset`; target < 60 KB for the hero on mobile, or replace with an SVG illustration.

## 9.6 CSS architecture

```
src/styles/
  tokens.css            # --cs-* custom properties (light + [data-bs-theme=dark])
  bootstrap.scss        # Sass variables mapped to tokens + selective Bootstrap imports
  base.css              # reboot additions, typography, :focus-visible, reduced-motion
  utilities.css         # few app utilities (visually-hidden, stack, cluster)
src/components/**/X.module.css   # component styles (Vite CSS Modules), no global selectors
src/landing/landing.module.css   # only for the marketing pages, lazy-loaded with the route
```
Rules:
- **No raw hex values** outside `tokens.css`. Enforced by **stylelint** (`color-no-hex` except in tokens, `declaration-no-important`, `selector-max-specificity`).
- No element-level margins or fonts outside `base.css`; no `outline:none` without a `:focus-visible` replacement.
- `prefers-reduced-motion` and `forced-colors` (Windows high contrast) supported in `base.css`.
- Spacing scale `--cs-space-1…8` (4 px base), radius `--cs-radius-sm/md/lg` (6/10/16 px), elevation `--cs-shadow-1/2` (subtle, consistent).
- Budget: app CSS ≤ 35 KB gzip total; fonts ≤ 120 KB; no icon font.

## 9.7 Theme switching (Light · Dark · System)

### 9.7.1 Options offered

| Option | Behaviour | Default |
|--------|-----------|---------|
| **Light** | "CoreSync Light": brand palette from §9.3 on near-white surfaces | |
| **Dark** | "CoreSync Night": deep navy surfaces derived from the logo navy, softened text, lighter brand blue | |
| **System** | Follows the OS setting (`prefers-color-scheme`) and switches live when the OS changes (e.g. at sunset on macOS/iOS/Android) | ✔ for new users and anonymous visitors |

Later (optional, cheap once tokens exist): a **High contrast** variant (pure black/white, 7:1+ text, thicker focus rings). It also honours Windows `forced-colors` automatically through `base.css`.

### 9.7.2 Theme tokens

Both themes define the **same token names** (`tokens.css`); components never reference raw colours. Light values are in §9.3. Dark values, with contrast checked against their actual backgrounds:

| Token | Light | Dark | Dark contrast |
|-------|-------|------|---------------|
| `--cs-bg` | `#F8FAFC` | `#0F172A` | — |
| `--cs-surface` (cards, dialogs) | `#FFFFFF` | `#1E293B` | — |
| `--cs-surface-2` (raised / hover) | `#F1F5F9` | `#273449` | — |
| `--cs-text` | `#1E293B` (14.0 on bg) | `#E2E8F0` | 14.5 bg · 11.9 surface ✔ |
| `--cs-text-muted` | `#475569` (7.2 on bg) | `#94A3B8` | 7.0 bg · 5.7 surface ✔ |
| `--cs-primary` (links, primary buttons) | `#1565C0`, white text 5.75 | `#5AA9FF`, **dark text `#0F172A`** 7.27 | 7.3 bg · 6.0 surface ✔ |
| `--cs-primary-hover` | `#0D4F9E` | `#8CC4FF` | 9.7 bg ✔ |
| `--cs-success` | `#15803D` | `#4ADE80` | 8.4 surface ✔ |
| `--cs-warning` (text/icon) | `#92400E` | `#FBBF24` | 8.8 surface ✔ |
| `--cs-danger` | `#C62828` | `#F87171` | 5.3 surface ✔ |
| `--cs-info` | `#0F766E` | `#2DD4BF` | 7.9 surface ✔ |
| `--cs-accent` (star, streak; decorative) | `#F59E0B` | `#FBBF24` | 8.8 surface |
| `--cs-border` (dividers) | `#CBD5E1` | `#334155` | decorative |
| `--cs-border-strong` (inputs, controls) | `#64748B` (4.76) | `#64748B` | 3.75 bg · 3.07 surface ✔ (≥ 3:1, WCAG 1.4.11) |
| `--cs-focus-ring` | `#0A94F5` + white inner ring | `#38A3FF` + `#0F172A` inner ring | 6.7 bg ✔ |
| `--cs-shadow-1/2` | soft grey shadows | almost none; elevation by lighter surface | — |
| `--cs-chart-1…8` | colour-blind-safe set | same hues, +15 % lightness | ≥ 3:1 vs surface |

Mapped onto Bootstrap 5.3 colour modes: `[data-bs-theme="light"]` / `[data-bs-theme="dark"]` override `--bs-body-bg`, `--bs-body-color`, `--bs-primary(-rgb)`, `--bs-border-color`, `--bs-link-color` and so on from the tokens, so react-bootstrap components (dropdowns, modals, tooltips, alerts, forms) theme automatically.

### 9.7.3 Value colours in both themes
The user picks **one** colour (stored once, theme-independent). Each palette colour has a **per-theme accent tint**, used for stripes, dots, chart series and borders, which must reach **≥ 3:1 against the theme surface**:

| Palette colour | Light accent (vs `#FFF`) | Dark accent (vs `#1E293B`) |
|----------------|--------------------------|----------------------------|
| Coral `#E5533D` | as is (3.73) | `#FF7A66` (5.73) |
| Amber `#F2A900` | `#B7791F` (3.64) | as is (7.28) |
| Sun `#FFD166` | `#A07A00` (3.98) | as is (10.2) |
| Lime `#8BC34A` | `#5A8F29` (3.89) | as is (6.97) |
| Emerald `#1F9D6B` | as is (3.45) | `#34C38F` (6.51) |
| Teal `#0E9AA7` | as is (3.39) | `#22C3D0` (6.82) |
| Sky `#38A3FF` | `#1F7FD6` (4.15) | as is (5.47) |
| Azure `#1565C0` | as is (5.75) | `#5AA9FF` (5.96) |
| Indigo `#4F46E5` | as is (6.29) | `#8B85FF` (4.80) |
| Violet `#8E44AD` | as is (5.87) | `#C084FC` (5.54) |
| Raspberry `#C2185B` | as is (5.87) | `#F06292` (4.78) |
| Slate `#64748B` | as is (4.76) | `#94A3B8` (5.71) |

- Palette tints are a static table in `src/theme/valuePalette.js`. For **custom colours**, `accentFor(color, theme)` adjusts OKLCH lightness step by step until the ratio against the surface is ≥ 3:1. When the colour is used as a background with text (chips, legacy cards), text is chosen by the higher-ratio rule (§9.3).
- Stored data never changes with the theme: no migration of existing value colours.

### 9.7.4 Frontend changes

1. **No flash of the wrong theme (FOUC):** a tiny inline script at the top of `index.html` (before CSS loads) resolves the theme and sets the attribute synchronously:
   ```html
   <meta name="color-scheme" content="light dark">
   <meta name="theme-color" content="#F8FAFC" media="(prefers-color-scheme: light)">
   <meta name="theme-color" content="#0F172A" media="(prefers-color-scheme: dark)">
   <script>
     (function () {
       var pref = 'system';
       try { pref = localStorage.getItem('coresync.theme') || 'system'; } catch (e) {}
       var dark = pref === 'dark' || (pref === 'system' && matchMedia('(prefers-color-scheme: dark)').matches);
       document.documentElement.setAttribute('data-bs-theme', dark ? 'dark' : 'light');
       document.documentElement.dataset.themePref = pref;
     })();
   </script>
   ```
   (Covered by the CSP plan: allowed via a hash, not `unsafe-inline`.)
2. **`ThemeProvider` + `useTheme()`** (`src/theme/ThemeContext.js`):
   - state: `preference` (`light|dark|system`) and `resolved` (`light|dark`);
   - listens to `matchMedia('(prefers-color-scheme: dark)')` changes when the preference is `system`;
   - applies `data-bs-theme` on `<html>`, updates `<meta name="theme-color">`, and briefly disables transitions during the switch (no colour animation flash);
   - persists to `localStorage['coresync.theme']`; syncs **other tabs** via the `storage` event (same mechanism as the session hint in plan 03);
   - **server sync:** when logged in, `setPreference()` also PATCHes the profile (debounced, fire-and-forget, with an error toast on failure); on login, refresh or session restore, `AuthContext` passes `profile.theme` to the provider (rules in §9.7.6).
3. **Theme switcher UI:**
   - **Header** (next to the language selector from plan 1): icon button showing the current mode (sun / moon / monitor icons from the icon set) → menu *Light · Dark · System* with a checkmark, `aria-label="Theme: System (dark)"`, keyboard-operable (react-bootstrap Dropdown). On mobile it's inside the menu sheet.
   - **Settings › Appearance** (plan 5 tab structure): a radio group with three preview tiles (mini mock of a card in each theme), plus a "Reduce motion" toggle (optional, mirrors `prefers-reduced-motion`).
   - Anonymous visitors get the header switcher too (stored locally only).
4. **Third-party and special surfaces:**
   - Google Sign-In button `theme="filled_black"` in dark mode; reCAPTCHA `theme="dark"` while it's still used (re-render on change). The in-house ALTCHA widget that replaces it (plans 4 and 13) is styled with our tokens.
   - react-day-picker, react-colorful and typeahead dropdown: override their CSS variables with tokens.
   - Logo: `logo-mono.svg` with `currentColor` (§9.5); illustrations use token colours; photos get a subtle dark overlay in dark mode.
   - Charts (plan 2): series colours from `--cs-chart-*`, read through `getComputedStyle` on theme change.
   - **Print / PDF export always uses the light theme** (`@media print` forces light tokens); **emails stay light** (most clients ignore dark CSS consistently).
5. **Code hygiene:** an ESLint/stylelint rule bans hex colours in JSX inline styles and CSS outside `tokens.css`. Existing inline `style={{ background: value.color }}` becomes `style={{ '--value-color': accentFor(color, theme) }}` with CSS using the variable.

### 9.7.5 Backend changes

- **Field:** `theme: Literal["light", "dark", "system"] = "system"` on the private account preferences, stored next to `language` from plan 1. Today that's the `users` document (`User` model); after the plan 5 split it stays in `users` (it's a private preference, not a social/profile field).
  - `db/model/user.py`: add `theme` to `User` (default `"system"`) and to `UserUpdate` (optional, `NON_NULLABLE` so `null` is rejected; enum validation gives 400 `VALIDATION_ERROR` for unknown values).
  - Returned automatically in every `User.to_json()` response: **login, Google/Facebook login, sign-up, `/auth/refresh`** (session restore after reload), and `PATCH /users/{id}`. So the theme is loaded on login with no extra request.
  - Updated through the **existing** `PATCH /users/{id}` (`{"theme": "dark"}`); partial updates already work (BE-04).
  - Sign-up accepts an optional `theme` (the visitor's local choice carries over into the new account); add it to `SIGNUP_FIELDS`.
- **No migration needed**: missing fields read as `"system"` (Pydantic default).
- **GDPR export** includes it; no other backend logic depends on it.
- **Tests:** default value on sign-up, accepted values, `null` and unknown values rejected, partial PATCH changes only `theme`, and the field is present in login/refresh payloads.

### 9.7.6 Resolution rules (which value wins)

| Situation | Theme applied |
|-----------|---------------|
| Anonymous visitor | `localStorage` → else `system` |
| Sign-up | local choice is sent with the sign-up request and saved on the account |
| Login / session restore on a device | **account value wins** (`profile.theme`) and is written to `localStorage`, so the next page load paints correctly before the API answers |
| User changes the theme while logged in | applied immediately → `localStorage` → `PATCH /users/{id}` (debounced 500 ms) |
| Another tab changes it | `storage` event → applied in all tabs |
| Another device changes it | picked up on the next login, refresh or reload (access-token refresh every ~13 min also returns the profile); optionally pushed live via the plan 8 SSE stream as a `preferences.updated` event |
| Logout | `localStorage` keeps the last theme (no flash on the landing page); not cleared |
| `system` | resolved live from `prefers-color-scheme`; `resolved` is never stored on the server |

### 9.7.7 Testing
- **Unit (Vitest):** resolution order, `system` reacting to a mocked `matchMedia` change, persistence, cross-tab `storage` sync, server PATCH debounce, account value overriding local on login, transition suppression, `accentFor()` reaching ≥ 3:1 for random colours in both themes.
- **Inline script test:** jsdom executes `index.html`'s head script with mocked storage and media to check the attribute is set before React mounts.
- **Visual regression:** Playwright screenshots of every main screen in **light and dark** × en/ru/es at 375 px and 1280 px.
- **Accessibility:** axe colour-contrast rules run in **both** themes in CI (0 violations); manual check of focus rings on value-coloured elements in both themes; Windows high-contrast smoke test.
- **Backend:** model and endpoint tests listed in §9.7.5.

## 9.8 Migration plan & estimates

| Phase | Scope | Est. |
|-------|-------|------|
| 1 | Tokens + colour system (light/dark), `getContrastColor` fix + curated value palette in the picker, global `:focus-visible` | 2 d |
| 2 | Bootstrap via npm (Sass, selective imports, theme variables); remove static Bootstrap CSS/JS, template `main.js`, AOS; CSS Modules for app components; delete `style.css` leftovers; stylelint | 3 d |
| 3 | Typography: self-hosted Inter Variable (Latin + Cyrillic), type scale, tabular numbers | 0.5 d |
| 4 | Icons: `<Icon>` wrapper + Lucide migration of the 36 usages; custom CoreSync icon set (designer: ~2–3 d for final art), category glyphs | 2 d dev + design |
| 5 | Logo SVGs, favicon/PWA icons, optimised images, empty-state illustrations | 1 d dev + design |
| 6 | Visual regression (Playwright screenshots light/dark × en/ru/es) + axe contrast checks in CI | 1 d |
| 7 | **Theme switching** (§9.7): dark tokens, per-theme value accents, no-FOUC script, ThemeProvider + header switcher + Settings › Appearance, third-party widget theming, print = light; BE `theme` field + tests | 3 d |
| **Total** | | **≈ 12–13 dev-days** + ~4–5 designer days (dark-theme review included) |

Do it **together with plan 4** (UI/UX): the new screens are built on the tokens and icons from day one. Dark mode is mostly token values once phase 1 exists; phase 7 adds the switching, persistence and edge cases.

**Acceptance criteria:**
- All text and UI components meet WCAG 2.2 AA contrast in light and dark themes (axe: 0 contrast violations).
- No icon font or unused framework CSS is shipped; app CSS ≤ 35 KB gzip.
- The brand blue replaces the template green everywhere.
- Russian renders in the brand font (no fallback); visible focus on every interactive element.
- Value colours from the palette always produce ≥ 4.5:1 text.
- Users can choose Light, Dark or System from the header and Settings; the choice applies instantly without a flash on reload, syncs across tabs, is stored on the account and restored on login on any device; print and PDF are always light.
