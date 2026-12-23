# I-09.05 · Bootstrap from npm with selective Sass imports

| Field | Value |
|-------|-------|
| **ID** | I-09.05 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-09.01 |
| **Source** | [`09-graphics-style.md`](../../09-graphics-style.md) §9.2 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `npm i bootstrap@5.3.x sass`; `src/styles/bootstrap.scss` importing only used parts
- [x] 2. Map Sass variables to tokens
- [x] 3. Remove `public/css/bootstrap*.css` link
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done: `npm i bootstrap@^5.3.8 sass` (sass in devDependencies); `src/styles/bootstrap.scss` imports only used parts (no carousel/offcanvas/placeholders/pagination) and a trimmed `$utilities` allow-list; brand Sass variables mirror `tokens.css` (a unit test enforces it). Removed `public/css/bootstrap.min.css` and its `<link>`. `bootstrap-icons.min.css`, AOS and the global `bootstrap.bundle.min.js` remain for I-09.10 and I-09.06.
- Cascade order is now explicit in `src/index.js`: Bootstrap < tokens < base < legacy. To keep it, `style.css` and `index.css` moved from `public/css/` to `src/styles/legacy/` and are imported (I-09.07 replaces them with CSS Modules).
- `vite.config.js`: Sass modern compiler, deprecation noise silenced (Bootstrap 5.3 uses `@import`; revisit with Bootstrap 6). Tests: `src/__tests__/util/bootstrapTheme.test.js`.
- Dark mode (I-09.16) will use Bootstrap colour modes; `variables-dark`/`root` are already imported.

## Value

Smaller, versioned CSS (~25 KB gzip) themed from our tokens instead of a 233 KB static copy.

## Acceptance criteria

- [x] Visual parity on all screens: verified at class level only (every class the source uses that old Bootstrap defined still exists; react-bootstrap's generated classes too). **Not compared by eye in a browser**: do a visual pass of landing, canvas, editors, settings and report before release.
- [x] CSS size measured and recorded: before = `bootstrap.min.css` 232.8 KB raw / 31.1 KB gzip + app CSS ≈ 5.5 KB gzip ≈ 36.6 KB gzip; after = one bundle (Bootstrap subset + tokens + base + legacy app CSS) 230.3 KB raw / 35.1 KB gzip. Only a small saving: the §9.2 estimate of ~25 KB gzip is not reachable until the template CSS is gone (I-09.07).

