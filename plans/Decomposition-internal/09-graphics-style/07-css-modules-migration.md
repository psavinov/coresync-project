# I-09.07 · Migrate app styles to CSS Modules; delete template CSS

| Field | Value |
|-------|-------|
| **ID** | I-09.07 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 1.5 d |
| **Depends on** | I-09.05 |
| **Source** | [`09-graphics-style.md`](../../09-graphics-style.md) §9.6 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Move component styles to `X.module.css`; landing styles to a lazy `landing.module.css`
- [x] 2. Delete `public/css/style.css` leftovers and unused `index.css` rules
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done: `src/styles/legacy/` deleted. ~100 unused template rules dropped (portfolio, team, services, facts, breadcrumbs, back-to-top, php-email-form, footer, the never-rendered call-to-action section — its images too, navbar `.dropdown` menus). Element rules (body, a, p, h1–h6, code, section) now live only in `base.css`; the old `index.css` body system-font stack (which silently overrode Inter) is gone.
- New files: `styles/vendor.css` (library-rendered classes: `.modal-content`, `*-modal`, `.rdp-day_today`, `.btn` cursor, `.alert-link`, Google button), `styles/utilities.css` (`.lnk`, `.text-justify`, `.c-pointer`, `.w-90`, `.w-md-*`, `.helper-text`, `.spinner-overlay`, `.loading-spinner`), `components/Header.module.css`, `components/ProfileBar.module.css`, `components/common/ColorPicker.module.css`, `landing/landing.module.css` (Main, About, Contact), `canvas/canvas.module.css` (whole canvas folder + report).
- IDs used as style hooks became classes (`.header`, `.logo`, `.main`, `.about`, `.contact`, `.canvas`, `.popover-notifications`); the ids stay for anchors. Our nav styles use `.nav` so Bootstrap's `.navbar` still applies. Library classes inside modules go through `:global()`. Behaviour hooks (`goal-handler`, `open-goals-handler`) stay plain strings.
- Vite: `css.modules.localsConvention: 'camelCaseOnly'`; Vitest processes only `*.module.css` with `classNameStrategy: 'non-scoped'`, so tests keep querying `.canvas-value-node` etc.
- Tests: `test-utils/appCss.js` (list of app CSS) feeds designTokens/baseStyles/typography checks; `cssArchitecture.test.js` (no legacy dir, no bare element selectors or `font-family` outside base.css, `:global()` for library classes). The 20-odd `!important`s remain for I-09.08 (stylelint `declaration-no-important`). Named colours `floralwhite`/`red`/`navy` → tokens.
- Not checked by eye in a browser — worth a visual pass of header, hero, canvas, report.

## Value

No more global selectors leaking into the app or 27 `!important`s fighting Bootstrap.

## Acceptance criteria

- [x] No global element margins/fonts outside `base.css` (`cssArchitecture.test.js`)

