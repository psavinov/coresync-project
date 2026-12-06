# CoreSync frontend

React 18 SPA built with [Vite](https://vitejs.dev/) and tested with [Vitest](https://vitest.dev/) + React Testing Library.
(Migrated from Create React App in 2025, FE-15/FE-19.) Languages: English (default), Russian, Spanish.

## Setup

```bash
npm ci
source Envs.sh          # optional, untracked: your REACT_APP_* settings (or export them / use .env.local)
```

Running the whole app locally (API, jobs, databases): see [`docs/local-development.md`](../../docs/local-development.md).

| Variable | Purpose |
|----------|---------|
| `REACT_APP_CORESYNC_SERVER` | API base URL, e.g. `http://localhost:8000`. Unset = same origin. |
| `REACT_APP_EVENTS_SERVER` | Live notifications (SSE) base URL, e.g. `http://localhost:8001` for the compose events service. Unset = the API URL (production: the reverse proxy routes `/events/*`) |
| `REACT_APP_GOOGLE_CLIENT_ID` | Google OAuth client id |
| `REACT_APP_STORAGE_SERVER` | Object storage origin for avatar uploads with the s3 backend (added to the CSP) |
| `VITE_RELEASE` | Release id shown in feedback and error reports (CI sets it to the image tag) |
| `REACT_APP_SOCIAL_TWITTER` / `_FACEBOOK` / `_INSTAGRAM` / `_LINKEDIN` | Optional social profile URLs (Contact section) |

Variables are read through `import.meta.env` and inlined at build time. Vite also accepts the `VITE_` prefix.

## Scripts

| Command | What it does |
|---------|--------------|
| `npm start` / `npm run dev` | Dev server on http://localhost:3000 (the backend's default CORS origin) |
| `npm run build` | Production build into `build/` |
| `npm run preview` | Serve the production build on port 3000 (registers the service worker, like production) |
| `npm test` | Vitest in watch mode |
| `npm run test:ci` | Run all tests once |
| `npm run test:coverage` | Tests + coverage (`coverage/`, thresholds: 90% lines, 85% branches) |
| `npm run lint` | ESLint (`eslint-config-react-app` rules + jsx-a11y strict + i18next) and stylelint, zero warnings allowed |
| `npm run typecheck` | TypeScript check of the `// @ts-check` modules against the generated API types |
| `npm run api:types` | Regenerate `src/util/api/schema.d.ts` from the backend's OpenAPI spec (or `make api-types` from the root) |
| `npm run e2e` | Playwright journeys against the isolated compose stack (`e2e/README.md`) |
| `npm run test:layout` / `test:visual` | Layout and screenshot checks (Playwright, port 3100) |
| `npm run i18n:check` | Missing / unused keys and placeholder parity |
| `npm run check:contrast` | Design-token contrast pairs (run after any token change) |
| `npm run lighthouse` | Build + Lighthouse on `/` and `/accessibility` (needs local Chrome; asserts ≥ 90) |

`npm run build` also enforces the budgets (CSS ≤ 35 KB gzip, page fonts ≤ 120 KB, initial JS ≤ 250 KB gzip).

## Wording and translations

Before writing or translating any user-visible text, follow the glossary and tone guide in [`docs/i18n/glossary.md`](../../docs/i18n/glossary.md) (EN · RU · ES terms, tone rules, open decisions).

- Strings live in `src/locales/<lang>/<namespace>.json` (`common`, `auth`, `canvas`, `report`, `settings`, `landing`, `errors`; plus `quotes`). Keys are semantic (`goal.editor.deadline_help`), plurals use `_one`/`_other`, placeholders `{{name}}`.
- In components: `const { t } = useTranslation('canvas')` and `t('goal.editor.title_new')` (react-i18next, set up in `src/i18n.js`). Each language/namespace file is its own chunk and loads on demand; missing translations fall back to English.
- Language: profile → `localStorage['coresync.lang']` → browser → `en`. `setLanguage(lang)` from `src/i18n.js` switches and remembers it; `<html lang>` follows.
- Which files still have hard-coded strings: [`docs/i18n/en-inventory.md`](../../docs/i18n/en-inventory.md).
- Checks: `npm run i18n:check` (missing keys, locale/placeholder parity, unused keys; also part of `npm test`). ESLint `i18next/no-literal-string` fails on hard-coded JSX text and text props; put brand/data strings in constants, not JSX literals.
- Translators without git: `npm run i18n:export -- --lang ru` writes `i18n-ru.csv` (key, English, translation, length hint); `npm run i18n:import -- --lang ru` checks placeholders and writes `src/locales/ru/*.json`.
- Pseudo-locale: in `npm start` the language menu offers "Pseudo (en-XA, dev)" — accented, bracketed, +40 % long text to spot untranslated strings, truncation and tight layouts. Never in tests or builds (`scripts/check-no-pseudo.mjs` runs after `npm run build`).

## Notes

- Source files keep the `.js` extension; `vite.config.js` enables JSX for them.
- Dates use `date-fns` through `src/util/dates.js`. API values are local ISO strings without an offset.
- The report's "Save as PDF" is the browser's print dialog with a print stylesheet (no PDF library).
- Google's sign-in script is loaded only where it's used (`src/components/common/WithGoogle.js`).
- The service worker (`public/sw.js`) only runs in production builds (`npm run build` + `preview`), never in `npm start`.
- Login state: the access token is kept in memory only, and a reload restores it from the httpOnly refresh cookie (`plans/03-cookie-session-plan.md`).
