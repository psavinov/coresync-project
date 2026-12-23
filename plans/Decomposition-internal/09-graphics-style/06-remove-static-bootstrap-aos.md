# I-09.06 · Remove global Bootstrap JS, template main.js and AOS

| Field | Value |
|-------|-------|
| **ID** | I-09.06 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 0.75 d |
| **Depends on** | I-09.05 |
| **Source** | [`09-graphics-style.md`](../../09-graphics-style.md) §9.2 changes 2 & 4 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Remove `bootstrap.bundle.min.js`, template `main.js`, AOS CSS/JS
- [x] 2. Replace landing animations with ~20 lines CSS + IntersectionObserver (reduced-motion aware)
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done: removed `public/js/bootstrap.bundle.min.js`, `public/js/aos.js`, `public/js/main.js` (template script, wasn't even loaded) and `public/css/aos.css`; `index.html` now loads only the Vite entry. The legacy "Disable AOS delay on mobile" rule is gone.
- `src/components/common/Reveal.js` (`<Reveal as effect="fade-up|fade-left|zoom-in" delay>`): IntersectionObserver adds `.is-revealed` once, then disconnects; no observer → shown immediately. CSS in `base.css` (`[data-reveal]`, `--cs-reveal-delay`, no delay ≤ 768 px, reduced motion → visible without transform). Used in Main (hero), About and the canvas container.
- Dropdowns/modals: only react-bootstrap drives them now; no `data-bs-toggle`/`data-bs-dismiss` markup exists, so nothing can toggle twice. Not clicked through in a browser.
- Tests: `Reveal.test.js` (fallback, observer path, reduced-motion CSS, no second runtime / single `<script>`).

## Value

Fixes double-toggle/focus bugs from two Bootstrap runtimes and drops ~110 KB of unused landing code.

## Acceptance criteria

- [x] Dropdowns/modals toggle exactly once (react-bootstrap is the only runtime; no data-bs-* toggles in markup)

