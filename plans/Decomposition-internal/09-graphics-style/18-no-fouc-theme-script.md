# I-09.18 · No-flash theme script and theme-color meta

| Field | Value |
|-------|-------|
| **ID** | I-09.18 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 0.25 d |
| **Depends on** | I-09.16 |
| **Source** | [`09-graphics-style.md`](../../09-graphics-style.md) §9.7.4 #1 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Inline head script (CSP hash noted) setting `data-bs-theme` from localStorage/system
- [x] 2. `color-scheme` and `theme-color` metas
- [x] 3. jsdom test executing the head script
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done: minified inline `<script>` is the first thing in `<head>` (before metas, links and the Vite module). Reads `localStorage['coresync.theme']` (invalid/absent/storage error → `system`), resolves `system` with `prefers-color-scheme` (no `matchMedia` → light), sets `data-bs-theme` and `data-theme-pref` on `<html>`.
- `src/theme/headScript.js` exports `THEME_STORAGE_KEY`, `THEME_HEAD_SCRIPT` (byte-identical copy) and `THEME_SCRIPT_CSP_HASH` (`sha256-N2k89gz9…`); the hash is noted in I-13.02's resume notes. Vite leaves the script untouched (built `index.html` has the same hash).
- Metas: `color-scheme: light dark`, `theme-color` `#F8FAFC` / `#0F172A` per `prefers-color-scheme` (replaced the single navy one).
- Tests: `src/__tests__/theme/headScript.test.js` executes the script in jsdom for 8 cases, checks position in `<head>`, sync with index.html, the hash and the metas.

## Value

Pages paint in the right theme from the first frame, no white flash in dark mode.

## Acceptance criteria

- [x] Attribute set before React mounts (synchronous script ahead of the module entry; tested)

