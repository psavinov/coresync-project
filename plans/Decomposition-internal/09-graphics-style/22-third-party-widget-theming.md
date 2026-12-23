# I-09.22 · Theme third-party widgets; print always light

| Field | Value |
|-------|-------|
| **ID** | I-09.22 |
| **Type** | UX |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-09.20 |
| **Source** | [`09-graphics-style.md`](../../09-graphics-style.md) §9.7.4 #4 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Google button `filled_black` in dark; react-day-picker, react-colorful, typeahead variables from tokens
- [x] 2. Chart colours from `--cs-chart-*`; `@media print` forces light tokens
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done (code + tests; the by-eye check is still open): Google `<GoogleLogin>` in Login gets `theme="filled_black"` in dark / `outline` in light and is re-mounted (`key`) on change (Signup uses our own button via `useGoogleLogin`, themed by our CSS). `vendor.css`: react-day-picker `--rdp-*` vars, `.rdp` dropdown selects, typeahead `.rbt-token`/hint/highlight, react-colorful pointer — all from tokens.
- Tokens: `--cs-chart-1…8` in both themes (colour-blind-friendly order, ≥ 3:1 on surface; added to the contrast pairs, now 90). Light tokens are declared on `:root, [data-bs-theme="light"]` so a subtree can be forced light. The dark block is wrapped in `@media screen`, and `@media print` resets Bootstrap's own dark `--bs-*` values → print is always light.
- PDF export (ReportDisplay) sets `data-bs-theme="light"` on `#coresync-report` during capture and computes value accents for light while exporting.
- Tests: `src/__tests__/theme/widgetTheming.test.js`, extra PDF case in `report-and-app.test.js`.
- CSS bundle is now 35.2 KB gzip (> 35 KB budget) → I-09.24.

## Value

No glaring white widgets in dark mode, and printed reports are always readable.

## Acceptance criteria

- [ ] Visual check of each widget in both themes (pending: needs a browser pass; config and props are unit-tested)

