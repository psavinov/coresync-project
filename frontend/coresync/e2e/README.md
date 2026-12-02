# End-to-end tests (Playwright, I-12.15)

Browser tests of the main journeys against the real backend in Docker. Nothing is mocked: sign-up solves the
ALTCHA proof of work in the browser, emails go through the worker to Mailpit, and live notifications come from the
events service over SSE.

```sh
npm run e2e              # start/refresh the E2E stack, then run the suite (≈ 1–2 min cold, ≈ 20 s warm)
npm run e2e:test         # suite only (stack already up); add -- --headed, --ui, -g "bell", --repeat-each 5
npm run e2e:report       # last HTML report (traces and screenshots of failures)
npm run e2e:reset        # wipe the E2E database and mailbox, start again
npm run e2e:down         # stop it and delete its volumes
```

First run only: `npx playwright install chromium`.

## How it runs

- **Stack**: `e2e/stack.mjs` runs the repo's `docker-compose.yml` as project `coresync-e2e` with `e2e/e2e.env`:
  its own database (`coresync_e2e`), volumes and ports, so it runs next to the everyday stack:
  API :18000 · events :18001 · Mailpit :18025 (UI) / :11025 · MongoDB :27018 · Redis :6380.
  Rate limits are off there (many sign-ups and logins from one IP in a minute).
- **SPA**: Playwright's `webServer` builds the app (`vite build`, ≈ 5 s) into `e2e/.build` with
  `REACT_APP_CORESYNC_SERVER=:18000` and `REACT_APP_EVENTS_SERVER=:18001`, and serves it with `vite preview` on
  :3100. Service workers are blocked so the PWA cache can't leak between tests.
- **Data**: every test makes its own user (`createUser()` in `helpers.js`, unique `e2e+…@example.com`), so tests
  run in parallel and never need a reset. `globalSetup` only empties the Mailpit mailbox.

## Helpers (`helpers.js`)

| Helper | What |
|--------|------|
| `createUser({ language, theme, tag })` | sign-up through the API with the ALTCHA solved in Node (takes ≈ 3 s: the minimum fill time) |
| `seedValueGoalAction(user, …)` | value → goal → daily action through the API |
| `api(method, path, { token, body })` | any API call; throws on non-2xx |
| `openApp(page, user)` / `logIn(page, user)` | log in through the header dialog (then open `/app`) |
| `waitForEmail(to, { subject })`, `firstLink(text, '/verify-email')` | read emails from Mailpit |
| `expectNoA11yViolations(page, testInfo, name)` (`axe.js`) | axe-core WCAG 2.2 A/AA + best-practice scan; serious/critical fail (soft, so one run lists every page); attaches an HTML table and the raw JSON to the report |

## Flows

| Spec | Journey |
|------|---------|
| `signup.spec.js` | sign-up form → "confirm your email" banner → link from Mailpit → confirmed, banner gone |
| `planning.spec.js` | catalogue value → goal with a minimum target → repeating action → Done on Today → report counts it |
| `report.spec.js` | report sections, History and Weekly review for a seeded plan |
| `notifications.spec.js` | new-login alert in the bell, a second login arrives live over SSE (and by email), Mark all read |
| `live-today.spec.js` | an action added elsewhere with a reminder due in ~1 min appears on an open Today page (SSE, no reload; ≈ 1–2.5 min: it waits for the minute scheduler) |
| `csp.spec.js` | the enforced CSP + security headers (I-13.02): anonymous pages, the sign-up ALTCHA proof of work and every app page record no `securitypolicyviolation` |
| `a11y.spec.js` | axe on every route (I-04.22): anonymous pages + log-in/sign-up dialogs, then every app page, the inbox and each settings tab for a seeded user in light and dark |
| `preferences.spec.js` | dark theme + Spanish apply at once and come back in a fresh browser after login |

## Writing tests

Select by role and accessible name (`getByRole`, `getByLabel`), as a screen-reader user would; editor dialogs
are named after the text you type, so use `page.getByRole('dialog')` while one is open. Don't sleep: wait for
the UI (`expect(...).toBeVisible()`) or for the request (`page.waitForResponse`), e.g. for the debounced
language/theme PATCH. New pages or dialogs: add them to `a11y.spec.js` (`npm run e2e:report` shows each scan under its test's attachments). Next in line: screenshots per locale (I-01.20). Keep the
Mac awake during a run (`caffeinate -i npm run e2e`): an idle sleep freezes the Docker VM and the scheduler.

## Layout and visual suites per locale (I-01.19, I-01.20)

`playwright.visual.config.js` uses the same stack (`npm run e2e:up`) but builds the SPA with `VITE_PSEUDO=1` into
`e2e/.build-visual` (port 3100, so don't run it at the same time as `npm run e2e:test`). Projects are
`<lang>-<width>` for en, ru, es, en-XA × 375, 1280.

- `npm run test:layout`: 375 px walk in en-XA, ru, es; fails on any element or text past the right edge.
  Screenshots of every screen: `e2e/.results-visual/<test>/<screen>.png`.
- `npm run test:visual`: compares landing, values, value, goal editor, report and settings (en, ru, es × 375, 1280
  × light, dark; dark projects are `<lang>-<width>-dark`) with `e2e/visual/__screenshots__/`, and runs axe
  `color-contrast` on each screen (0 violations of any impact; I-09.23). Email inputs, iframes and `<time>` are masked.
- `npm run test:visual:update`: accept intentional changes, then review the PNG diff in git before committing.
  It only rewrites shots that fail the 1% tolerance; use `--update-snapshots=all` after a small, intentional colour change.
  Baselines are rendered on macOS Chrome; other OSes render fonts slightly differently, so regenerate there.
