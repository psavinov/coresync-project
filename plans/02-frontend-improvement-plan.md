# CoreSync Frontend: Improvement Plan

Scope: `frontend/coresync` (React 18, CRA 5 / react-scripts, react-bootstrap). `frontend/vgf` is a separate static Bootstrap template with a PHP contact form; see FE-22. Reviewed.

Tests in `frontend/coresync/src/__tests__` wrap currently broken behaviour in `knownBug('FE-xx', …)`. Each test asserts the **correct** behaviour and passes while the bug exists. Once the bug is fixed the test fails with a message telling you to turn it into a plain `test()`. The `Tests` column shows how many known-bug tests guard each issue.

Fix the backend issues first (see `01-backend-improvement-plan.md`). Several FE symptoms are really BE bugs: empty lists (BE-01), goals losing their deadline (BE-05), the report crashing (BE-07), and recurrence names (BE-11).

## Status

All coding issues FE-01 to FE-16 are fixed. Every former `knownBug` guard is now a regular test.

| ID | Status | Change |
|----|--------|--------|
| FE-01 | ✅ | ActionEditor builds the dates with `atTime()` and `clone()`, so a one-off reminder keeps its start time. Its end is start + 1h. |
| FE-02 | ✅ | `RECURRENCE_RULES` is keyed by the backend rule names (`bi-weekly`), and older spellings are mapped. The select is controlled, so editing shows the stored rule. In the Google event, `UNTIL` is real UTC, each occurrence ends at the chosen end time, the summary is the action and the description is "value › goal". |
| FE-03 | ✅ | Title edits are saved. The duplicate check only looks at the current value's goals, ignores case and skips the goal being edited. The deadline is kept as a `Date`, so there's no more parsing of locale strings. Switching the deadline off sends `deadline: null`. |
| FE-04 | ✅ | `hideAchieved` reaches grandchildren. The `console.log` is gone. Action reminders are offered to every user, not only Google sign-ins. |
| FE-05 | ✅ | The `selecteValue` typo is fixed, so the selected card is highlighted. |
| FE-06 | ✅ | A coefficient of 0 scores `0.00` (green) with a "well balanced" explanation. Orphaned goals and values no longer crash the report. The typo is fixed. |
| FE-07 | ✅ | New `util/api/client.js`: one `request()` that checks `res.ok`, parses JSON defensively and throws `ApiError{message,status,error}`. It only sends Content-Type with a body, sends no User-Agent, adds `X-Timezone`, base64-encodes credentials as UTF-8, and reports 401s on authenticated calls so the app can log out. The phantom GET-by-id calls are removed. Every form shows the server's message. The canvas shows load errors. |
| FE-08 | ✅ | AuthContext rewrite. One `setSession()` is used by every flow. Expiry comes from the JWT `exp`. The refresh timer is a `useRef` that is re-armed on every session change and after reload, and fires 5 min before expiry. `POST /auth/logout` revokes the session on the server. Any authenticated 401 ends the session. The token is no longer logged. `signup` and `updateProfile` update state themselves. **Follow-up done (plans/03):** the access token lives in memory only, and the session survives reloads through an httpOnly, rotating refresh cookie. Nothing secret is kept in web storage. |
| FE-09 | ✅ | `NotificationsPopover` is defined at module level, and the table has a `<tbody>`. Notifications reload on tab focus and when the day changes, always with the latest token. |
| FE-10 | ✅ | Date of birth is optional (sent as `null`, never "today"). Placeholders are fixed. Client-side checks cover name, email format, a password of at least 8 characters, matching passwords, terms and captcha. `source` is no longer sent. |
| FE-11 | ✅ | Settings only sends `EDITABLE_FIELDS`. An empty date of birth shows as empty, inputs are always controlled, and placeholders are fixed. Geocoding falls back to town/village/municipality/county, and the helper text says data goes to OpenStreetMap. Changing the email shows a verification note. |
| FE-12 | ✅ | `calculateNodeCoordinates` always places at least one card per row (no infinite loop). The dead `calculateTreePositions` is removed. |
| FE-13 | ✅ | `normalizeHex` handles `#rgb`. `getContrastColor` and `rgbToHex` no longer throw on unexpected input. |
| FE-14 | ✅ | Quotes are picked once per mount (`useStableRandom`). ProfileBar uses react-bootstrap's `popperConfig` instead of a manual `createPopper`. The dead `ActionsDisplay` path and the unused `selectedAction` breadcrumb props are removed, and `parentGoalId` starts as `null`. Values stay sorted by weight after add and update. `DatePickerPopover` uses `selected`. `DATE_FORMAT` is simply `'L'`. |
| FE-15 | ✅ | **Migrated from CRA to Vite 5 + Vitest 2.** `vite.config.js` keeps the `.js` sources (JSX enabled), the `REACT_APP_*` variable names (`envPrefix`, read through `import.meta.env`; unset API URL means same origin), port 3000 and the `build/` output. `index.html` moved to the project root. The tests run on Vitest/jsdom with `@testing-library/jest-dom/vitest` (Jest APIs mapped to `vi.*`), with coverage thresholds of 90% lines and 85% branches. ESLint keeps the `react-app` rules in `.eslintrc.cjs`. `react-scripts` (1,222 packages) is removed, and `node_modules` went from about 930 MB to 300 MB. `Envs.sh` points to port 8000. CI runs lint, tests with coverage, and the build. |
| FE-19 | ✅ | **`moment` replaced with `date-fns`** through `src/util/dates.js` (parse and format local ISO strings, `atTime`, UTC RRULE `UNTIL`); `DATE_FORMAT` is now `'P'`. `html2pdf.js` is loaded on demand when a PDF is exported, so the main bundle is **474 kB instead of 1,114 kB** (gzip 153 vs 342 kB). |
| FE-16 | ✅ | `DialogShell` wraps every modal: role=dialog, aria-modal, a labelled title, Escape closes it, Tab is trapped, and focus is restored on close. `clickable()` gives role, tab stop, Enter/Space and an aria-label to every clickable span/icon. The bell and "Get Started" are real buttons. The logo has alt text. Social icons only become links when `REACT_APP_SOCIAL_*` URLs are configured. |
| FE-17 | ✅ | CSP and security headers (I-13.02). |
| FE-18 | ✅ | In-app dialogs and toasts (I-04.04), new responsive layout, loading and empty states (plan 04). |
| FE-20 | ✅ | English, Russian and Spanish (plan 01). |
| FE-21 | ✅ | The old committed build is removed (BI-006). |
| FE-22 | ✅ | The unrelated template is removed. |

Verified (after the Vite migration): 362 Vitest tests, 99% lines / 95% branches (v8 coverage), `npm run lint` clean, `vite build` succeeds, and the dev server and preview were smoke-tested. An end-to-end API walk against a real MongoDB with the frontend's request shapes passed all 17 checks.

---

## Part A: Coding issues

### A1. High

| ID | Issue | Where | Tests |
|----|-------|-------|-------|
| FE-01 | **One-off reminders are saved one hour late.** `moment(endDate \|\| currentStartDate.add(1, "hour"))` calls `add()`, which *mutates* `currentStartDate`, so `start_date` shifts by +1h whenever there is no end date (every non-repeating action). Use `currentStartDate.clone().add(...)`. | `canvas/ActionEditor.js` `handleSave` | 1 |
| FE-02 | **The recurrence rule is broken end-to-end.** The select option is `biweekly`, the map key is `biWeekly` and the backend expects `bi-weekly`. Choosing "Bi-weekly" gives `undefined`, which silently saves as `daily`. The `<Form.Select>` is uncontrolled, so editing always shows "Daily" and saving overwrites the stored rule. In the Google event, `UNTIL` is local time with a `Z` suffix (wrong by the UTC offset), the end ignores the chosen end time (always start + 1h), and `summary` is the goal title while `description` is the action. | `canvas/ActionEditor.js` | 2 |
| FE-07 | **API layer.** 24 near-identical `fetch` wrappers. They never check `response.ok`, so a Flask HTML 500 becomes a `SyntaxError` and a non-JSON 4xx/5xx can reach `successCallback`. Error messages are read as `error.response?.data?.message` (an axios idiom), so the server's message never shows in Login, Settings, ValueEditor or GoalEditor. They set the forbidden `User-Agent` header and send `Content-Type: application/json` on GET/DELETE (forcing CORS preflight). `getValueAPICall`, `getGoalAPICall` and `getActionAPICall` call endpoints that don't exist. `btoa(email:password)` throws on non-Latin-1 passwords. Load failures in MyCoreSync are swallowed (`() => {}`), so the user just sees an empty canvas. | `util/api/*.js`, all forms | 9 |
| FE-08 | **Session handling.** The client "session" is 5 min but the JWT lasts 45 min. The refresh timer id lives in `sessionStorage` and is never re-armed after a reload, so a reloaded tab never refreshes its token. `console.log(credentialResponse)` **logs the Google ID token**. `signup` and `updateProfile` don't update React state (callers patch this with `setProfile`). The token is stored in `sessionStorage`, which is readable by any XSS. Typo `EXPIRTATION_TIME`. | `context/AuthContext.js` | 5 |

### A2. Medium

| ID | Issue | Where | Tests |
|----|-------|-------|-------|
| FE-03 | Editing a goal **discards the new title** (`goalObject.title = selectedGoal.title`). The duplicate-title check runs across *all* values' goals, not just the current value. Dates are formatted with `DATE_FORMAT` (`'L'`) and later parsed back with `moment(str)`, a non-ISO parse that triggers deprecation warnings. | `canvas/GoalEditor.js` | 2 |
| FE-04 | GoalCard: the "achieved" toggle sends a partial update that wipes the deadline (backend issue BE-05; fix it there). Grandchildren ignore "Hide achieved goals" because the recursive `GoalCard` doesn't receive the filter. `console.log(actions)` runs on every render. Action reminders are only offered when `profile.source === "google"`, so password users can never create actions. Make this a product decision: reminders without Google Calendar should be possible. | `canvas/GoalCard.js`, `GoalsDisplay.js` | 2 |
| FE-05 | A typo `selecteValue=` in MyCoreSync means `ValuesDisplay` never gets `selectedValue`, so the selected card is never highlighted and every click re-selects. | `canvas/MyCoreSync.js` | 1 |
| FE-06 | Report: `Number(coef \|\| -1)` turns a *perfect* score of 0 into "N/A – no goals". `valueScore === 0` compares a string with a number, so the green state is unreachable. A goal whose value is missing crashes the page (`value.color` of undefined). Typo "arw". | `canvas/ReportDisplay.js` | 3 |
| FE-10 | Signup: when DOB is left empty it **sends today's date** as the date of birth. The DOB placeholder reads "Email". The form can be submitted without solving the captcha. Google signup takes the email from a client-side userinfo call but still asks for a password, which pairs with backend issue BE-15 to allow account pre-hijacking. No email or password validation. | `components/Signup.js` | 3 |
| FE-11 | Settings: PATCH sends the *whole* profile (`token`, `_id`, `source`, dates). An empty DOB shows today's date. The Name placeholder reads "Email". The location input starts `null`, so React warns about switching from uncontrolled to controlled. "Locate me" sends coordinates to Nominatim with no consent and ignores `town`/`village`. Email changes take effect with no re-verification. | `components/Settings.js` | 3 |

### A3. Low

| ID | Issue | Where | Tests |
|----|-------|-------|-------|
| FE-09 | Header: the `Notifications` component is created inside render with `memo`, so it remounts on every render. `<tr>` sits directly in `<Table>` with no `<tbody>`, which is invalid DOM. Notifications are only fetched when the profile changes (every token refresh), never when the day rolls over. | `components/Header.js` | 1 |
| FE-12 | `calculateNodeCoordinates` **loops forever** when `screenWidth < 90px`, because `Math.round(w/180) = 0`. `calculateTreePositions` is dead code with a NaN comparator on string ids. | `util/positionUtil.js` | `test.todo` |
| FE-13 | `getContrastColor` mis-handles 3-digit hex (`#fff` → white text on white). `rgbToHex` throws on empty or named colours. | `util/colorUtil.js` | 2 |
| FE-14 | Misc: random quotes are re-picked on every render, so the text flickers. ProfileBar calls `createPopper` manually on top of react-bootstrap and never destroys it (`@popperjs/core` is not a declared dependency either). CanvasToolbar renders an `ActionsDisplay` with `actions={[]}` and no handlers (dead path). `ToolbarBreadcrumb` reads `setSelectedAction` and `selectedAction.title`, which are never provided. `parentGoalId` initial value is `false`. `addValue` breaks the weight ordering. `DatePickerPopover` passes `today=` instead of `selected=`, so the chosen date isn't highlighted. `DATE_FORMAT` is derived through an elaborate hack that always yields `'L'`. | various | 2 |
| FE-15 | Tooling: CRA/react-scripts is deprecated. The boilerplate `App.test.js` failed (removed and replaced). No ESLint/Prettier in CI. Both `moment` and `date-fns` are bundled. `Envs.sh` points to port **5000**, but the backend listens on **8000**. | `package.json`, `Envs.sh` | none |
| FE-16 | Accessibility: clickable `<span>` and `<i>` elements have no role, tab stop or keyboard handler. "Modals" are static `div.modal.show` elements with no focus trap, Esc or `aria-modal`. The logo has empty `alt`. The social icons in Contact are not links. | components | 1 |

---

## Part B: Non-coding issues

| ID | Sev. | Issue | Action |
|----|------|-------|--------|
| FE-17 | **Critical** | No CSP. | Use `.env.local` (git-ignored) for public `REACT_APP_*` values only. Add a CSP that allows Google, reCAPTCHA and Nominatim. |
| FE-18 | Medium | UX: `window.alert` and `confirm` are used for deletes and errors. The canvas is absolutely positioned, which breaks on small screens. There are no loading or error states when canvas data fails (FE-07). | Shared `<ConfirmDialog>` and toast components, a responsive layout, and skeleton and empty states. |
| FE-19 | Medium | Performance: `moment` (≈300 kB with locales) plus `html2pdf.js`, both loaded eagerly. | Replace moment with `date-fns` (already a dependency). `React.lazy` the report and PDF export. |
| FE-20 | Low | No i18n, although the product targets Spain. | `react-intl` or `i18next` once the copy is stable. |
| FE-21 | Low | A stale production build is committed into `backend/src/frontend`. | Build in CI and serve from a CDN or S3, or have Flask serve the artifact produced by CI. |
| FE-22 | Low | `frontend/vgf` is an unrelated Bootstrap template with a PHP mail form (`forms/contact.php`) that nothing deploys. | Delete it or move it to its own repo. |

---

## Part C: Phased roadmap

**Phase 0 (≈½ day):** delete `Envs.sh` (FE-17). Fix the port mismatch. Remove the token `console.log` (FE-08).

**Phase 1: correctness (≈2 days)**
1. A single `apiClient` (`request(method, path, {token, body})`) that checks `res.ok`, parses JSON safely, and throws `ApiError{status, message}`. Migrate every call site. Delete the phantom GET-by-id calls (FE-07).
2. Forms show `error.message` from `ApiError`. MyCoreSync shows load errors (FE-07).
3. ActionEditor: `clone()` the dates, use a controlled repeat select, and share one `RECURRENCE` enum with the backend (`daily|weekly|bi-weekly|monthly|yearly`). Fix the Google event times (FE-01, FE-02).
4. GoalEditor title, scoped duplicate check, ISO date handling (FE-03). Pass `hideAchieved` recursively and remove the `console.log` (FE-04).
5. `selectedValue` typo (FE-05). Report score and orphan handling (FE-06).
6. Signup and Settings: optional DOB, send only the edited fields, captcha required (FE-10, FE-11).

**Phase 2: auth and state (≈2 days)**
7. Rework AuthContext: one `setSession()` used by every flow, a timer re-armed on mount from the stored expiry, expiry derived from the JWT `exp`, and logout on 401 from `apiClient` (FE-08). Longer term, move to an httpOnly refresh cookie (needs BE-16).
8. Consider TanStack Query for canvas data (caching, refetch, error states) instead of the hand-written CanvasContext.

**Phase 3: quality and platform (ongoing)**
9. Migrate from CRA to Vite + Vitest (the tests are RTL, so they port as-is). ESLint (react-hooks, jsx-a11y), Prettier, CI running `npm run test:coverage` with a coverage gate (FE-15).
10. Accessibility pass, real modals, a ConfirmDialog component, a responsive canvas (FE-16, FE-18).
11. Drop moment and lazy-load the report and PDF export (FE-19). i18n (FE-20). Deployment cleanup (FE-21, FE-22).

---

## Part D: Test suite (delivered)

```
frontend/coresync/
  package.json                 # + test:ci / test:coverage scripts, jest transform for ESM @uidotdev/usehooks
  src/setupTests.js            # env, mocks for Google OAuth, reCAPTCHA, html2pdf; fetch reset
  src/test-utils/index.js      # knownBug(), fixtures, jsonResponse(), flushPromises()
  src/__tests__/util/utils.test.js            # colorUtil, positionUtil, screenUtil, dateUtil, quotes, DatePickerPopover
  src/__tests__/api/api.test.js               # all 24 API wrappers (URL, method, auth, body, success/error/network)
  src/__tests__/context/AuthContext.test.js   # login/google/signup/logout/refresh timer/focus/update
  src/__tests__/context/CanvasScroll.test.js  # CanvasContext CRUD ×3 entities, ScrollContext, ScrollHandler
  src/__tests__/components/auth-forms.test.js # Login, Signup
  src/__tests__/components/layout.test.js     # Header + notifications, Main, ProfileBar, Settings, About, Contact
  src/__tests__/components/edge-cases.test.js # extra branches (Main, Signup, Settings, CanvasToolbar)
  src/__tests__/canvas/values.test.js         # ValueCard, ValuesDisplay, ValueEditor, ToolbarBreadcrumb, CanvasToolbar
  src/__tests__/canvas/goals.test.js          # GoalEditor, GoalCard, GoalsDisplay
  src/__tests__/canvas/actions.test.js        # ActionEditor (incl. Google Calendar flow), ActionsDisplay
  src/__tests__/canvas/report-and-app.test.js # ReportDisplay
  src/__tests__/canvas/integration.test.js    # full <App/> with real providers, fetch mocked at the network edge
```

Run:
```bash
cd frontend/coresync
npm run test:ci          # or: npm run test:coverage
```

Current result: **344 passed, 0 known-bug guards left, 94.5% lines / 92.1% branches / 87.8% functions.**
