# I-13.02 · CSP and security headers for the SPA (report-only → enforce)

| Field | Value |
|-------|-------|
| **ID** | I-13.02 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 0.75 d |
| **Depends on** | I-12.02, I-09.18 |
| **Source** | [`13-security-privacy-compliance.md`](../../13-security-privacy-compliance.md) §13.3 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. nginx config: CSP per §13.3 (theme script hash, Google Identity, Stripe later), `frame-ancestors 'none'`
- [x] 2. Start report-only; enforce after clean reports
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. One policy source, `frontend/coresync/src/security/headers.js` (CSP + nosniff, Referrer-Policy, Permissions-Policy with `geolocation=(self)` for "Locate me", COOP `same-origin-allow-popups` for Google sign-in, CORP, HSTS without preload). Used by the image (`scripts/write-nginx-headers.mjs` → `/etc/nginx/snippets/security-headers.inc`, included in every location of `nginx/default.conf`) and by `vite preview` (E2E, Lighthouse). The dev server sends none (Vite's inline HMR scripts).
- No `unsafe-inline`: theme script by hash; ALTCHA moved to its external build (`altcha/external` + `altcha/altcha.css`, worker file via `workerurl`; `assetsInlineLimit` never inlines .js as data:); `public/security.html` styles moved to `security.css`. ALTCHA's 1.3 KB CSS has its own 3 KB "vendor widget" budget in `check-budget.mjs` (app CSS stays 34.2 / 35 KB).
- Third parties allowed, each commented: GSI (`accounts.google.com/gsi/`), Google Calendar API, Nominatim (until I-05.19), Google Maps embed (B-016, owner decision). Add Stripe/Sentry when they arrive.
- Report-only → enforce: `CSP_ENFORCE=false` (build arg / env) sends `Content-Security-Policy-Report-Only`. Default is enforce: the E2E suite visits every route + the ALTCHA proof of work with zero `securitypolicyviolation` events (detector checked against injected inline style/script). Collecting real reports needs I-13.03 (add `report-to` then).
- Lighthouse 93–94 / 100 / 100 on public pages; `csp-xss` audit passes.
- Input from I-09.18: the inline theme script in `index.html` must be allowed by hash, `THEME_SCRIPT_CSP_HASH` in `frontend/coresync/src/theme/headScript.js` (a unit test keeps it in sync). No `unsafe-inline`.

## Value

Blocks injected scripts and clickjacking on the web app.

## Acceptance criteria

- [x] App works under the enforced CSP locally (`e2e/tests/csp.spec.js` + the full E2E suite, 12/12)

