# I-12.15 · Local E2E: compose stack + first Playwright flows

| Field | Value |
|-------|-------|
| **ID** | I-12.15 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 1.5 d |
| **Depends on** | I-12.03 |
| **Source** | [`12-platform-operations.md`](../../12-platform-operations.md) §12.2 E2E |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Playwright project against compose (api, worker, mongo, redis, mailpit)
- [x] 2. Flows: sign-up + verify (Mailpit API), values → goals → actions, report, notifications, theme/locale
- [x] 3. `npm run e2e` script + seed/reset helpers
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `frontend/coresync/playwright.config.js` + `e2e/` (README, `e2e.env`, `stack.mjs`, `config.js`, `helpers.js`, `global-setup.js`, `tests/{signup,planning,report,notifications,preferences}.spec.js`). `@playwright/test` 1.65 devDependency; `npx playwright install chromium` once.
- Stack: the repo `docker-compose.yml` as project `coresync-e2e` with `e2e/e2e.env` (DB `coresync_e2e`, API :18000, events :18001, Mailpit :18025/:11025, Mongo :27018, Redis :6380, `RATELIMIT_ENABLED=false`), so it runs beside the everyday stack. Compose gained `APP_BASE_URL`, `API_BASE_URL`, `RATELIMIT_ENABLED`, `MAILPIT_PORT`, `MAILPIT_SMTP_PORT` variables. SPA: Playwright `webServer` runs `vite build` into `e2e/.build` + `vite preview` on :3100; service workers blocked.
- Scripts: `npm run e2e` (stack up + suite), `e2e:test`, `e2e:up`, `e2e:down`, `e2e:reset`, `e2e:report`; `make e2e`. Docs: `e2e/README.md`, `docs/local-development.md` (compose path A now verified for real).
- Fixed on the way (found by actually running compose): events service crashed (`gunicorn -k gevent` needs `packaging`, now pinned + relocked); worker/scheduler were "unhealthy" (image HTTP healthcheck) → Redis-ping healthcheck; **B-012** compose API hung after a few page loads (SSE streams used up gthread threads) → `REACT_APP_EVENTS_SERVER` sends `/events/*` to the events service.
- Logged, not fixed: B-013 inbox times off by the UTC offset, B-014 inbox popover role `tooltip`, B-015 `/?login=1` ignored, B-016 Google Maps on the landing page without consent.
- Unblocks I-08.17 (live Today Playwright), I-04.22 (axe on every route), I-01.20 (locale screenshots).

## Value

Key user journeys are verified end to end on a laptop before any release.

## Acceptance criteria

- [x] Suite green locally, < 5 minutes (≈ 21 s with the stack up, ≈ 43 s from wiped volumes; 20/20 with `--repeat-each 4`)

