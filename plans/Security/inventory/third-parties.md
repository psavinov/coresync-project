# Third parties, browser requests, cookies and storage (SR-22)

Built from the code, the SPA CSP (`frontend/coresync/src/security/headers.js`) and a live capture with a
clean Chromium profile against the local `web` image (`scans/sr22/third-party-requests.json`).

## Requests to third parties

| Third party | Where | When | Data sent | Before consent? | Verdict |
|---|---|---|---|---|---|
| Google Maps embed (`www.google.com/maps/embed`, `maps.gstatic.com`, `maps.googleapis.com`, `fonts.googleapis.com` from the frame) | landing `/` (Contact section) | only after the visitor allows external media or clicks "Load the map" (since 963eea1) | IP, UA, referrer; Google's own frame cookies possible | no | ✅ SF-038 fixed |
| Google Identity Services (`accounts.google.com/gsi/`) | sign-in, sign-up, re-auth dialogs; action editor calendar option | only when those screens open and a client id is configured (I-04.26) | IP, UA; Google cookies on accounts.google.com | only on screens the user opened to sign in | needed for the sign-in the user asked for; disclose in cookie notice (SF-039) |
| Google Calendar API (`www.googleapis.com/calendar/v3`) | action editor | user clicks "add to Google Calendar" and grants the token | event title/time the user chose | no (user action) | user's instruction |
| Google ID token verification (server) | `/auth/google`, sign-up | sign-in | none sent (public keys fetched) | n/a | ✅ |
| Facebook Graph (server, dormant) | `/auth/fb` | only if configured | the user's FB token | n/a | SF-004 |
| SMTP relay / recipients' mail providers | worker | service mail; marketing with consent | email, name, template params | n/a | DPA with the relay: E-13.04 |
| S3-compatible storage (optional) | api, worker | if configured | avatars, attachments | n/a | processor, DPA: E-13.04 |
| User webhooks, calendar feed clients | worker / feed URL | user configured | user's own data | n/a | user's instruction |
| Analytics, error tracking, CSP reports, feature flags | **first party** (`/api/v1/events`, `/api/v1/client-errors`, `/api/v1/csp-reports`, flags in the API) | — | no third party | — | ✅ no external SDKs |
| Fonts, icons, scripts | self-hosted (Vite bundle, Lucide icons) | — | — | — | ✅ (only the Maps frame pulls Google Fonts) |
| Stripe (Stripe Payments Europe, Ltd., Ireland; Stripe, Inc., US) | payments, subscriptions, invoices, tax (built, off in the beta) | email, name, language, `metadata.user_id`; billing address, tax id and payment details entered on Stripe's pages | processor; independent controller for fraud prevention and its legal duties; US transfer under the DPF / SCCs | Stripe DPA (accepted with the account) | ✅ in the privacy policy (SF-041) |
| AI provider, push (FCM/APNs) | not built | — | — | — | — |

## Cookies and storage

| Name | Kind | Set when | Purpose | Class |
|---|---|---|---|---|
| `__Secure-cs_refresh` (Path=/auth, HttpOnly, Secure, SameSite) | cookie | sign-in | refresh token | strictly necessary |
| `coreSyncHasSession` | localStorage | sign-in | "try refresh on load" hint, no secret | strictly necessary |
| `coreSyncProfile` | sessionStorage | signed in | cached profile for this tab | strictly necessary |
| `coresync.offlineProfile` | localStorage | signed in (PWA) | `_id` + name for offline check-ins | strictly necessary (requested PWA function) |
| `coresync.theme`, `.lang`, `.motion`, `.sidebar`, `.installDismissed`, `coresync-toasted` | localStorage | user choice | UI preferences | strictly necessary (user-requested) |
| `coresync.visits` | localStorage | app use | counts visits to time the install prompt | preference / functional; no identifier |
| `coreSyncAnonId` | sessionStorage | first analytics event | random id per browser session for aggregate analytics | optional: stored only with the cookie choice's statistics consent (since 963eea1) |

Clean-profile capture: landing, `/?login=1`, `/help`, `/accessibility` set **no cookies and no storage**. Since 963eea1 the choice itself is stored as `coresync.cookieConsent` (strictly necessary) after the visitor decides.

## Analytics and error reports

- Event props are validated against `analytics/events.json` (ids, slugs, counts, enums only; no free text, no
  emails); without consent events carry no actor; with consent the actor is an HMAC with a rotating salt.
- Error reports keep a hashed user on the latest sample only; URLs are cut to origin + path; CSP reports likewise.
- IPs are not stored with events.

## Processors (DPA / region / transfer)

Deployment-specific and not yet contracted: SMTP relay, S3 storage, hosting → E-13.04 (DPAs) and E-13.05 (RoPA).
Google (Maps embed, GSI) is a US transfer (EU–US Data Privacy Framework); it must be listed in the privacy policy
and cookie notice (SF-039).
