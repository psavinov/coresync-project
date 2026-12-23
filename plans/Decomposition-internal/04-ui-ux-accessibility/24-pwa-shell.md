# I-04.24 · PWA: manifest, service worker, offline Today, install prompt

| Field | Value |
|-------|-------|
| **ID** | I-04.24 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 1.5 d |
| **Depends on** | I-04.15, I-09.13 |
| **Source** | [`04-ui-ux-accessibility.md`](../../04-ui-ux-accessibility.md) §4.4 PWA |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Vite PWA plugin: manifest, app-shell caching, runtime cache for Today data
- [x] 2. Offline banner; read-only Today from cache
- [x] 3. Install prompt UX (deferred, not on first visit)
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. No plugin: a hand-written `public/sw.js` (registered in production only, `util/serviceWorker.js`, `sw.js?api=<API origin>`): navigations network-first with the cached shell `/` as offline fallback, `/assets/*` cache-first, and Today's API reads (`/users/<id>/values|goals|actions|actions/due-today|action-logs|follow-through|report`, GET only, API origin only) network-first with the cached copy offline; logout posts `clear-data` to drop cached API data. Manifest: `id`/`scope` "/", `start_url` "/app", description, Today/Report shortcuts.
- Offline start: `AuthContext` keeps `{_id, name, language}` (never a token or email) in `coresync.offlineProfile`; when the refresh call fails without a status (no network) and a session hint exists, it opens a read-only session (`profile.offline`, `token: null`, no refresh timer) and refreshes on `online`. 401/403 or logout clears it and the SW data. `OfflineBanner` (status) in the shell; Today's Done/Skip are disabled offline (`util/useOnline.js`). `InstallPrompt`: keeps `beforeinstallprompt`, offers "Install / Not now" from the 3rd visit, remembered.
- Lighthouse 11 PWA category on the production preview: 100 (installable manifest, maskable icon, splash, themed omnibox). Tests `__tests__/components/pwa.test.js` (offline session, banner, prompt, SW routing in a fake worker, manifest), Today read-only. A real airplane-mode walk on a phone is still to do.

## Value

CoreSync can be installed on a phone's home screen and opens (read-only Today) even offline.

## Scope

**Out (other tasks):**

- Web Push (E-11)

## Acceptance criteria

- [x] Lighthouse PWA installable check passes locally
- [x] Today renders offline from cache

