# Test-plan specs

Playwright specs for the manual test plans in `testplans/01–25`. Each test title starts with the case IDs it covers, e.g. `COM-006..009/011 · Invite, …`. Results of the first run are in [`../RUN-2026-12-13.md`](../RUN-2026-12-13.md).

## Run

```bash
make e2e-up                       # or start the coresync-e2e compose project: API :18000, events :18001, Mailpit :18025
testplans/specs/run.sh            # all plans
testplans/specs/run.sh tests/15-community.spec.mjs -g "COM-006"
W=1 testplans/specs/run.sh tests/18-19.spec.mjs   # admin/limit tests change shared settings: run them alone
```

`run.sh` links `frontend/coresync/node_modules` and runs Playwright with `playwright.config.mjs`. The config builds the SPA and serves it with `vite preview` on :3100, with the E2E API URLs in the CSP. An already running preview is reused, so start it with the same `REACT_APP_*` variables. Reports go to `.report/` (HTML) and `results.json`.

## How it works

- **`fx.mjs`** holds the fixtures. It re-exports `frontend/coresync/e2e/helpers.js` and adds:
  - `persona({plan, verified, aged, data, …})`: a user created through the API. `data` seeds the values Health, Family and Growth, each with a goal and an action.
  - `member(plan, {values})` and `rematch(users)`: Community-ready users (catalogue values, consent, discoverable). `rematch` then recomputes their signals and matches.
  - `admin()`: an admin with two-step on, logged in with a TOTP code.
  - `apiLogin`, `inbox` and `totp`.
  - `py(code)`: runs Python inside `coresync-e2e-api-1` and **asserts the database is `coresync_e2e`**. The specs never touch any other database.
- **`global-setup.mjs`**:
  - Turns on the dark `social` flag. Teardown turns it off again.
  - Imports the sample GeoNames cities.
  - Generates the upload fixtures into `files/`. `fixtures/small.jpg` is the one committed image.
- **Tools:**
  - `why.sh <pattern>` prints the error and snapshot lines of failed tests.
  - `node explore.mjs <script.mjs>` runs an exploration script `(page, fx, snap, ctx, browser)` and prints aria snapshots.

## Critical journeys on every browser (BR-06)

`BROWSERS=all ./run.sh` adds Firefox and WebKit (Safari) projects that run only the critical journeys (`CRITICAL` in `playwright.config.mjs`); Chromium still runs everything. Install the engines once with
`npx playwright install firefox webkit`. Run it before each beta wave and after changes to layout or auth.

| Journey | Spec |
|---------|------|
| Sign up, verification email, confirm | SIGN-001 |
| Log in | AUTH-001 |
| Onboarding wizard | ONB-001 |
| First value from the catalogue | VAL-003 |
| First goal | GOAL-003 |
| First action | ACT-001 |
| Today: check in, undo | TOD-001 |
| Report | REP-001 |
| Two-step on and off | ACC-010 |
| Delete account | ACC-070 |
| AI draft on Free | GOAL-025 |

Checkout and invites to Community aren't in the list for wave 1: billing is off and Community is closed. Phones
aren't covered yet: the journeys use the desktop header (BI-015); until then check them by hand on a real phone
before each wave.

## Notes

- **Expected failures:** tests whose title says "fails until B-NNN" fail on purpose until that bug is fixed (see
  `plans/2026-Improvements/Bugs/Known-Bugs.md`). Any other failure is either a bug or the plan drifting from the app:
  check the plan case against the app before filing.
- **Account age:** `persona({ aged: true })` (the default) also moves the onboarding finish date 30 days back, because
  Today shows insights only 7 days after onboarding. Use `aged: false` for a brand-new account.
- **"More options":** editors keep optional fields (colour, importance, deadline, reminders) folded, and remember
  the choice per user. `openMore(dialog)` opens the section if it's closed.
- **Throttling is off on the E2E stack.** AUTH-005 (login slowdown) needs the dev stack.
- **Billing is off on the E2E stack** (no Stripe key). `25-billing.spec.mjs` puts subscriptions in place with
  `billing.service.sync_subscription` and a Stripe-shaped object (the same role changes the webhook job makes), and mocks
  the on-sale catalogue and the checkout URL with `page.route`. Cases marked **Needs: Stripe** in plan 25 (paying on
  Stripe's page, Manage billing, test-clock renewals, VAT, reconciliation) are manual, on the dev stack with a sandbox key.
- **AI isn't served on the E2E stack.** GOAL-022/025/026, PLN-010/011 and ADM-014 can't be fully verified there.
- **Manual only:**
  - Google sign-in and Calendar.
  - PWA install (PWA-001 checks only the manifest) and PWA-003.
  - Screen readers (A11Y-005) and the full keyboard journey (A11Y-002).
  - How emails look in mail clients (NOT-012).
  - Random surveys (SUR-001/002/004).
  - A week-long idle session (SEC-003).
  - A check-in across midnight (TZ-004): the server's clock can't be moved from a test.
  - HTTPS/HSTS on staging (SEC-014).
