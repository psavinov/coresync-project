# SR-09 · Frontend & browser security: CSP, XSS sinks, storage, third-party scripts

| Field | Value |
|-------|-------|
| **ID** | SR-09 |
| **Type** | Review |
| **Status** | ✅ Done |
| **Phase** | P2 · Application surface |
| **Estimate** | 0.5 d |
| **Depends on** | SR-07 |
| **Standards** | ASVS V3 (web frontend), V14.3 (client-side data) |
| **Related tasks** | I-13.01–I-13.03, B-016, B-031, B-032 |
| **Owner** | Claude (review pass) |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Scope confirmed: code paths, routes and data listed
- [x] 2. Review checklist walked (every item ticked or marked N/A with a reason)
- [x] 3. Suspected issues verified (PoC, test or config evidence)
- [x] 4. Findings filed as `Findings/SF-NNN-*.md` and listed below
- [x] 5. Summary written, outputs saved, review marked ✅

### Resume notes

- Done. No new findings.

## Objective

The SPA can't be turned against its user: strict CSP, no dangerous sinks, no secrets or sensitive data left in the browser.

## Scope

**In:**

- SPA source, built bundle, nginx headers, service worker, PWA cache, BroadcastChannel/postMessage, third-party scripts (Google, Stripe, maps)

**Out:** see README rules of engagement.

## Review checklist

- [x] CSP enforced (not report-only) on all pages; no `unsafe-inline`/`unsafe-eval`; hashes/nonces current; `frame-ancestors`, `base-uri`, `object-src` set → one source `src/security/headers.js` → nginx snippet (`scripts/write-nginx-headers.mjs`, Dockerfile) and `vite preview`; `CSP_ENFORCE` defaults to enforcing; `script-src 'self' 'sha256-…' accounts.google.com/gsi/client` (hash of the inline theme script, `theme/headScript.js`), no `unsafe-*`; `object-src 'none'`, `base-uri 'self'`, `form-action 'self'`, `frame-ancestors 'none'`; reports to `/api/v1/csp-reports`. Headers `always` and repeated in every nginx location (add_header inheritance). Plus nosniff, Referrer-Policy, Permissions-Policy, COOP, CORP, HSTS
- [x] Grep sinks: `dangerouslySetInnerHTML`, `innerHTML`, `href={…}` with `javascript:`, `window.open`, `eval`, `new Function` → only `Help.js:61` / `WhatsNew.js:26`, both build-time HTML from repo Markdown (`scripts/markdown.mjs` escapes, link targets limited to `/`, `#`, `https://`); no `innerHTML`/`eval`/`new Function`/`window.open`; the only data-driven external `href` (AI crisis resources, `AiResult.js:26`) is scheme-checked (`https?://` else `tel:` digits only); other dynamic hrefs are internal routes or `webcal:` of our feed URL
- [x] Open redirects: `next`/`returnTo`/`?login=` parameters only allow same-origin paths → no redirect parameter exists; `?login=1` is compared to the literal `'1'` and navigates to fixed `/app` or `/` (`routes/LoginLink.js`); route-guard state is internal
- [x] postMessage/BroadcastChannel: origin checked, no sensitive data broadcast → no `window` message listeners; BroadcastChannel `coresync-sse:<userId>` is same-origin by spec and carries that user's own notification events between their tabs; the SW message channel only accepts `{type: 'clear-data'}`
- [x] Storage: what's in localStorage/sessionStorage/IndexedDB/service-worker cache; cleared on logout; no PII cached for offline after logout → localStorage: theme, motion, sidebar, install prompt, what's-new, session hint, offline profile stub (id, name, language; removed on logout), weekly-review progress (`coresync.review.<userId>.<week>`: step + goal ids, no content; kept so a review resumes; acceptable); sessionStorage: anonymous analytics id per tab; IndexedDB: offline check-in queue (cleared on logout); SW Cache Storage `coresync-data-v1`: Today's API reads (values/goals/actions/report = special-category content) for offline use, deleted on logout via `clear-data`. Residual: if the session just expires and nobody logs out, the offline cache stays until the next sign-out/sign-in on that device (by design of I-04.24 offline Today; noted for SR-21/23 transparency)
- [x] Source maps and env variables in the production bundle: no secrets, no internal URLs → `sourcemap: 'hidden'` (no `sourceMappingURL`), `.map` files 404 in nginx (`location ~ \.map$`; regex wins over the `/assets/` prefix) and are mounted only into the API for de-minification; bundle env: API/events URLs, Google client id (public by design), social links, release; built bundle grep: no keys, connection strings or internal hosts
- [x] Third-party scripts: SRI where possible, loaded only after consent where required (B-016), minimal origins → only Google Identity Services (`gsi/client`, versionless and served dynamically by Google, so SRI isn't possible; pinned by CSP path) for sign-in; Google Maps embed iframe on the landing contact block (B-016, owner decision until consent tooling, SR-22); analytics is first-party (`POST /api/v1/events`), anonymous per-tab id without consent, identified only after opt-in (I-14.05); no Stripe/Sentry yet
- [x] Clickjacking, reverse tabnabbing (`rel=noopener`), autocomplete on sensitive fields → `frame-ancestors 'none'` (SPA) + `X-Frame-Options: DENY` (API); every `target="_blank"` has `rel="noreferrer"` (implies noopener) or `noopener noreferrer`; password fields use `current-password` / `new-password`, OTP `one-time-code`
- [x] Dependency-level XSS (markdown renderer, rich text editor) versions and config → none used (no markdown/rich-text/sanitizer packages in `package.json`); React 18 escapes text; Markdown only at build time from repo files

## Method & tools

browser devtools, CSP Evaluator (offline), grep/Semgrep

## Outputs

- Findings filed: none

## Findings

| ID | Finding | Severity | Status |
|----|---------|----------|--------|
| — | No new findings | — | — |

## Summary

**Solid:** a strict, enforced, single-source CSP with hash-allowed inline script and reporting; no dynamic HTML
sinks; no redirect parameters; tokens never in browser storage (SR-05); offline data cleared on logout; hidden source
maps not served.

**Residual (no finding):** offline API cache survives a silent session expiry on that device until the next
logout/login (by design, I-04.24; transparency in SR-23); Maps embed before consent is the accepted B-016 item (SR-22).

**Not done:** in-browser devtools pass of the running image (SR-24 dynamic testing).

## Acceptance criteria

- [x] Every checklist item is ticked or N/A with a reason
- [x] Every confirmed issue has an SF file; no finding lives only in notes
- [x] Outputs saved and linked above
