# I-04.01 · react-router v6 with lazy routes

| Field | Value |
|-------|-------|
| **ID** | I-04.01 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | — |
| **Source** | [`04-ui-ux-accessibility.md`](../../04-ui-ux-accessibility.md) §4.2 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Add react-router v6; route map from §4.2 (`/app`, `/app/values`, `/app/values/:id`, `/app/goals/:id`, `/app/report`, `/settings/*`)
- [x] 2. Lazy-load route components (code splitting); auth-guarded `/app/*`
- [x] 3. Redirect legacy single-page state to routes
- [x] 4. Tests for guards and 404
- [x] 5. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done: `react-router-dom@6`. Routes in `App.js` `AppShell`: `/` landing, email paths (`/verify-email`, `/reset-password`, `/forgot-password`) → landing, `/app`, `/app/values`, `/app/values/:valueId`, `/app/goals/:goalId`, `/app/report`, `/settings/*` (dialog over canvas), `*` → NotFound. Landing/CanvasRoute/NotFound are lazy chunks.
- `routes/RequireAuth.js`: spinner while session restores, else redirect to `/` with `state.login` → header opens login.
- Legacy `setOpenCanvas()` now navigates; MyCoreSync/CanvasToolbar are URL-controlled under `CanvasRoute`, local state when standalone. Header closes the canvas only on real logout.
- `/app` shows the canvas until the Today screen exists. Tests: `src/__tests__/routes/routing.test.js`; setupTests resets URL to `/`.

## Value

The app gets real URLs: back/forward work, screens can be bookmarked and shared (e.g. a report link for a coach).

## Acceptance criteria

- [x] Browser back stays inside the app (tested)
- [x] Each route chunk loads lazily (separate chunks in the build)

