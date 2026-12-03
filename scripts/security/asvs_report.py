"""Build docs/security/asvs-l2.md from the ASVS 5.0.0 flat JSON + the assessment below (I-13.15).

    backend/.venv/bin/python scripts/security/asvs_report.py scripts/security/asvs-5.0.0-en.flat.json docs/security/asvs-l2.md

The JSON is OWASP's official file (github.com/OWASP/ASVS, 5.0/docs_en, CC BY-SA 4.0). Edit REQ/SECTION below when a
control changes and re-run; the script refuses to write if any L1/L2 requirement has no status.
"""
import json, sys
SRC, OUT = sys.argv[1], sys.argv[2]
OK, PART, GAP, NA = "✅", "🟨", "❌", "N/A"
# Chapter / section defaults, then per-requirement overrides: (status, evidence)
SECTION = {
 "V4.3": (NA, "No GraphQL."), "V4.4": (NA, "No WebSockets; live updates use SSE over HTTPS with the Bearer token (I-08.09)."),
 "V5.1": (NA, "No file uploads yet; avatar upload (I-05.12) must add this before it ships."),
 "V5.2": (NA, "No file uploads yet (I-05.12)."), "V5.3": (NA, "No user files stored."),
 "V6.5": (NA, "No MFA yet (I-13.04 will add TOTP + recovery codes; these rules are its acceptance criteria)."),
 "V6.6": (NA, "No SMS/phone OTP; email links are covered under V6.4."),
 "V10.2": (NA, "No OAuth code flow as client: Google Identity Services returns an ID token to the SPA."),
 "V10.3": (NA, "Not an OAuth resource server; own JWT access tokens are covered in V9."),
 "V10.4": (NA, "Not an authorization server."), "V10.6": (NA, "Not an OpenID Provider."), "V10.7": (NA, "Not an authorization server."),
 "V12.1": (OK, "Reverse proxy: `ssl_protocols TLSv1.2 TLSv1.3` (`proxy/default.conf`, I-08.19); production TLS terminates at the same proxy."),
 "V17.1": (NA, "No WebRTC."), "V17.2": (NA, "No WebRTC."), "V17.3": (NA, "No WebRTC."),
 "V1.4": (NA, "Python and JavaScript are memory-safe; no native extensions of our own."),
}
REQ = {
 "V1.1.1": (OK, "JSON bodies parsed once by Flask (`util/http.json_body`); no manual URL/HTML decoding before validation."),
 "V1.1.2": (OK, "Escaping happens at the sink: React text rendering, Jinja/MJML autoescape for email, PyMongo BSON."),
 "V1.2.1": (OK, "API returns JSON only; SPA renders through React (no `dangerouslySetInnerHTML` in `src/`); email templates autoescape."),
 "V1.2.2": (OK, "FE URLs contain only server-issued ULIDs, numbers and ISO dates (no free text in paths or queries, `util/api/*.api.js`); BE email links are fixed templates with url-safe tokens."),
 "V1.2.3": (OK, "JSON produced by `json.dumps`/`jsonify`; no inline scripts (CSP without `unsafe-inline`)."),
 "V1.2.4": (OK, "PyMongo with dict filters, no `$where`/string queries. Ids from JSON bodies pass `util/http.body_id` (plain string, no `$` prefix) before any filter, and every query is scoped by `user_id` (B-027, 2026-12-02)."),
 "V1.2.5": (OK, "No shell or subprocess calls in the app (`backend/src`)."),
 "V1.2.6": (NA, "No LDAP."), "V1.2.7": (NA, "No XPath."), "V1.2.8": (NA, "No LaTeX."),
 "V1.2.9": (OK, "No regexes built from user input (search uses exact fields)."),
 "V1.3.1": (NA, "No rich-text/HTML input; all user text is plain text."),
 "V1.3.2": (OK, "No `eval`/`new Function` (CSP blocks `unsafe-eval`); no `pickle`/unsafe YAML in the BE."),
 "V1.3.3": (OK, "User text only goes to React text nodes, email templates (autoescaped) and JSON."),
 "V1.3.4": (NA, "No user-supplied SVG."), "V1.3.5": (NA, "No user Markdown/CSS/templates."),
 "V1.3.6": (OK, "Outbound calls only to fixed hosts (Google token verification, Facebook Graph `GRAPH_API`, SMTP/IMAP from config); no user-supplied URLs are fetched."),
 "V1.3.7": (OK, "Email templates are files compiled at build time (MJML); user data only as escaped variables."),
 "V1.3.8": (NA, "No JNDI."), "V1.3.9": (NA, "No memcache; Redis keys are built from hashes/ids, not raw input."),
 "V1.3.10": (OK, "No `%`/`format` on user-controlled format strings; logging uses lazy `%s` args."),
 "V1.3.11": (OK, "Mail sent via `email.message.EmailMessage` (header folding/validation); recipients come from verified account emails; subjects are templates."),
 "V1.5.1": (OK, "XML is not parsed except ARF/DSN mail parts via the stdlib `email` package (no XML entity resolution)."),
 "V1.5.2": (OK, "Only JSON deserialisation into dicts, then Pydantic models; no pickle/object deserialisation."),
 "V2.1.1": (OK, "Validation rules live in Pydantic models (`db/model/*`) and are mirrored to the FE as error codes (I-01.10, `docs/api`)."),
 "V2.1.2": (PART, "Cross-field rules exist in code (deadline vs. start, goal → value ownership, review focus ≤ 3) but are not listed in one document."),
 "V2.1.3": (PART, "Limits are in code (`MAX_BATCH`, rate limits, SSE caps, review focus max) and partly in runbooks; no single limits document. Plan-based limits come with RBAC (I-07.06)."),
 "V2.2.1": (OK, "Pydantic models with types, lengths, ranges and enums on every create/update."),
 "V2.2.2": (OK, "All validation is server-side; FE validation (I-04.12) is UX only."),
 "V2.2.3": (OK, "Ownership and consistency checks on linked items (BE-14: value/goal/action must belong to the user and be active)."),
 "V2.3.1": (OK, "Multi-step flows are enforced server-side: email change needs the confirm token (B-018), reset needs the emailed token, onboarding state is per step (`PUT /onboarding`)."),
 "V2.3.2": (PART, "Implemented limits: batch size, review focus, rate limits. Per-user quotas on object counts arrive with `check_limit` (I-07.06)."),
 "V2.3.3": (PART, "Multi-document changes (account deletion cascade, batch create) are not wrapped in Mongo transactions; deletion is idempotent and retried, batch create validates all first. Accepted for now."),
 "V2.3.4": (NA, "No limited-quantity resources."),
 "V2.4.1": (PART, "Per-IP limits on auth, refresh, challenge, client errors, events, export; ALTCHA on sign-up. No general per-user limit on CRUD endpoints → add with I-07.06 usage counters."),
 "V3.2.1": (OK, "API: `Content-Security-Policy: default-src 'none'`, `nosniff`, JSON content type (`util/security_headers.py`)."),
 "V3.2.2": (OK, "React renders text as text nodes; no `innerHTML` in `src/`."),
 "V3.3.1": (OK, "Refresh cookie `__Secure-cs_refresh`: `Secure`, `HttpOnly`, prefixed (B-024, 2026-12-02); dev mode over plain HTTP keeps `cs_refresh`."),
 "V3.3.2": (OK, "`SameSite=Lax` on the refresh cookie plus custom header + Origin check on its endpoints (`require_same_origin_client`)."),
 "V3.3.3": (PART, "`__Secure-`, not `__Host-`: kept `Path=/auth` so the refresh secret never travels with other requests (decided with B-024); host-only unless `COOKIE_DOMAIN` is set."),
 "V3.3.4": (OK, "Refresh cookie is `HttpOnly`; access token is kept in memory only."),
 "V3.4.1": (PART, "HSTS 1 year + `includeSubDomains` from the SPA nginx (`src/security/headers.js`) and on API responses over HTTPS; the API part depends on `TRUST_PROXY` in production. The local reverse proxy adds none itself."),
 "V3.4.2": (OK, "CORS allowlist from `CORS_ORIGINS`; `*` refused outside dev mode when credentials are used (`config.py`)."),
 "V3.4.3": (OK, "SPA: enforced CSP without `unsafe-inline`/`unsafe-eval`; the one inline theme script is allowed by hash (`src/security/headers.js`, I-13.02) + reports (I-13.03); API: `default-src 'none'`."),
 "V3.4.4": (OK, "`X-Content-Type-Options: nosniff` on API and nginx."), "V3.4.5": (OK, "`Referrer-Policy: strict-origin-when-cross-origin` (API, SPA); `no-referrer` on unsubscribe pages."),
 "V3.4.6": (OK, "`frame-ancestors 'none'` (+ `X-Frame-Options: DENY`) on API and SPA."),
 "V3.5.1": (OK, "Bearer tokens (not cookies) on all data endpoints; cookie endpoints need `X-CoreSync-Client` + allowed Origin."),
 "V3.5.2": (OK, "Cookie endpoints require a custom header, which forces a preflight; CORS allowlist rejects other origins."),
 "V3.5.3": (OK, "State changes use POST/PUT/PATCH/DELETE. Exception: `GET /email/unsubscribe` only shows a confirmation page; the change is the RFC 8058 POST."),
 "V3.5.4": (OK, "SPA, API and events service are separate origins/ports in compose and production; admin is API-only."),
 "V3.5.5": (OK, "No `window` message listeners of our own; the only channel is a same-origin `BroadcastChannel` between tabs (`NotificationsContext.js`); Google GSI handles its own messages."),
 "V3.7.1": (OK, "Current React/Vite toolchain; no Flash/Silverlight/ActiveX."),
 "V3.7.2": (OK, "No redirects to user-supplied destinations; in-app navigation uses fixed routes."),
 "V4.1.1": (OK, "Flask `jsonify`/`returns_json` set `application/json`; HTML pages set `text/html; charset=utf-8`."),
 "V4.1.2": (PART, "The local proxy listens on HTTPS only; the production proxy config (HTTP→HTTPS redirect for the SPA only, none for the API) is written at first deploy."),
 "V4.1.3": (OK, "`ProxyFix(x_for=1, x_proto=1)` only when `TRUST_PROXY` is set; `X-Request-ID` accepted only if it matches a strict pattern."),
 "V4.2.1": (OK, "The nginx reverse proxy (I-08.19) sits in front of gunicorn and rejects ambiguous Content-Length/Transfer-Encoding framing."),
 "V6.1.1": (OK, "Threat model A1–A3, A20 (`docs/security/threat-model.md`) documents rate limits, per-account throttle, ALTCHA."),
 "V6.1.2": (OK, "`util/passwords.CONTEXT_WORDS`: product name and vocabulary in EN/RU/ES, documented in code with the user's name/email added per check (B-026, 2026-12-02)."),
 "V6.1.3": (OK, "Password, Google and (optional) Facebook sign-in are documented in the threat model with their controls."),
 "V5.4.1": (OK, "Only download: data export ZIP with a server-generated filename (`util/data_export.build_zip`), `Content-Disposition: attachment`."),
 "V5.4.2": (OK, "Export filename built from a fixed prefix and the date (ASCII only)."),
 "V5.4.3": (NA, "No files from untrusted sources are served."),
 "V6.2.1": (OK, "Minimum 8 characters (`util/passwords.MIN_LENGTH`)."), "V6.2.2": (OK, "`POST /users/:id/password` (Settings › Security)."),
 "V6.2.3": (OK, "Current password required (`auth/account.py`)."), "V6.2.4": (OK, "Local leaked-password blocklist + zxcvbn ≥ 2 at sign-up, reset and change."),
 "V6.2.5": (OK, "No composition rules."), "V6.2.6": (OK, "Password fields use `type=password`."),
 "V6.2.7": (OK, "Paste allowed; `autocomplete=current-password` / `new-password` (`Login.js`, `AccountSecurity.js`)."),
 "V6.2.8": (OK, "Verified exactly as typed: no case changes, trimming or truncation; every character counts (salt-keyed HMAC-SHA-256 pre-hash, B-023)."),
 "V6.2.9": (OK, "Up to 256 characters in any script: `util/passwords.hash_password` = bcrypt(base64(HMAC-SHA-256(salt, password))) (B-023, 2026-12-02)."),
 "V6.2.10": (OK, "No forced rotation."), "V6.2.11": (OK, "Context words go to zxcvbn on every check, and passwords made only of them plus digits/symbols (`Coresync2026!`) are refused (B-026)."),
 "V6.2.12": (OK, "SHA-1 breached-password blocklist (`util/passwords.is_breached`)."),
 "V6.3.1": (OK, "Per-IP 10/min, per-account 20 failures / 15 min (B-019), uniform errors and timing."),
 "V6.3.2": (OK, "No default accounts; staff = the `admin` role, granted only by CLI (`scripts.grant_role`), none by default."),
 "V6.3.3": (OK, "TOTP + recovery codes for every user (optional, I-13.04); **required for staff**: the admin/moderation API needs MFA on the account and a session that passed it (401 `MFA_REQUIRED`, I-13.05)."),
 "V6.3.4": (OK, "All pathways are listed (password, Google, Facebook if configured, email links); Facebook is disabled unless configured."),
 "V6.4.1": (OK, "No system-generated passwords; email tokens are 32 random bytes, single use, 1 h / 24 h."),
 "V6.4.2": (OK, "No hints or secret questions."),
 "V6.4.3": (PART, "Reset by emailed single-use token, ends other sessions; there's no MFA yet to bypass. Must stay true when I-13.04 lands."),
 "V6.4.4": (NA, "No MFA yet (I-13.04 recovery codes)."),
 "V6.8.1": (OK, "Google/Facebook link by verified email only; a verified Google login revokes the password of an unverified account (A5)."),
 "V6.8.2": (OK, "Google ID tokens verified with `google.oauth2.id_token.verify_oauth2_token` (signature, issuer, audience, expiry)."),
 "V6.8.3": (NA, "No SAML."), "V6.8.4": (NA, "No authentication-strength requirements from the IdP."),
 "V7.1.1": (OK, "Documented in the threat model (A23): access token 15 min, absolute session 168 h, no separate inactivity timeout by owner decision with rationale (B-025)."),
 "V7.1.2": (PART, "Unlimited concurrent sessions, listed and revocable in Settings › Security; not written down as a policy."),
 "V7.1.3": (OK, "Google is used only to sign in; our own session starts after verification; documented in the threat model."),
 "V7.2.1": (OK, "Tokens verified only by the API/events service (`auth/tokens.authenticate`)."),
 "V7.2.2": (OK, "Short-lived JWT + rotating reference refresh token."),
 "V7.2.3": (OK, "Refresh secret `secrets.token_urlsafe(32)`; only sha256 stored."),
 "V7.2.4": (OK, "Every login creates a new session and token; logout revokes it."),
 "V7.3.1": (OK, "Documented decision (B-025, threat model A23): the 7-day session is not shortened by inactivity; re-authentication after 168 h."),
 "V7.3.2": (OK, "`session_max_age_hours` (168) caps the session from the original `auth_time`; refresh can't extend it."),
 "V7.4.1": (OK, "Logout revokes the session; access tokens carry `sid` and are rejected at once."),
 "V7.4.2": (OK, "Account deletion removes sessions and bumps nothing left to use (I-05.09 cascade)."),
 "V7.4.3": (OK, "Password change/reset ends other sessions; `logout-all` exists."),
 "V7.4.4": (OK, "Profile menu → Log out on every app page."),
 "V7.4.5": (GAP, "No admin endpoint to end a user's sessions → **I-07.10**."),
 "V7.5.1": (PART, "Password change needs the current password; email change is confirmed by a link to the new address and can be cancelled from the old one (B-018), but needs no re-authentication → **I-13.06**."),
 "V7.5.2": (PART, "Users can view and end sessions (`GET/DELETE /users/:id/sessions`) without re-authenticating → **I-13.06**."),
 "V7.6.1": (OK, "Our session is independent of Google's; documented."), "V7.6.2": (OK, "Google sign-in needs a click; no auto sign-in / One Tap auto-select."),
 "V8.1.1": (PART, "Rule = owner-only access via `token_required` (path `user_id` = token `sub`) + staff gate; written in the threat model (A11/A14) but no authorization matrix yet → RBAC docs with I-07.02/I-07.09."),
 "V8.1.2": (PART, "Field-level rules exist as allowlist models (`UserUpdate`, serializers) but aren't documented separately."),
 "V8.2.1": (OK, "`token_required` on every user route, `staff_required` on admin routes; enforced by `test_every_user_and_admin_route_requires_a_token` (all `/users/<user_id>` and `/admin/` routes answer 401 without a token)."),
 "V8.2.2": (OK, "Path `user_id` must equal `sub` (403, tested on every user route by `test_another_users_resources_are_refused`); queries filter by `user_id`."),
 "V8.2.3": (OK, "Serializers return allowlisted fields; update models allowlist writable fields (A10)."),
 "V8.3.1": (OK, "All checks server-side; FE hiding is cosmetic."), "V8.4.1": (OK, "Single-user tenancy enforced by `user_id` scoping; no shared tenants yet."),
 "V9.1.1": (OK, "PyJWT verifies the HMAC before reading claims."), "V9.1.2": (OK, "`algorithms=[\"HS256\"]` only."),
 "V9.1.3": (OK, "Keys only from config (`SECRET_KEY`, `SECRET_KEY_PREVIOUS`); `kid` only selects among them."),
 "V9.2.1": (OK, "`exp` required and checked."),
 "V9.2.2": (OK, "Access tokens carry `token_use: access` and `authenticate()` refuses any other type (B-022, 2026-12-02)."),
 "V9.2.3": (OK, "Access tokens carry `aud: coresync-api`, required by `auth/tokens.authenticate` for API and events service; pre-B-022 tokens refused after 2026-12-31 (B-022, 2026-12-02)."),
 "V9.2.4": (OK, "One HMAC key, but every access token is audience-restricted (`aud`) and typed (`token_use`); new token kinds must use their own `aud` (B-022)."),
 "V10.1.1": (OK, "Google ID token goes only from the SPA to our API; our access token only to our API/events service."),
 "V10.1.2": (OK, "ID token verified (audience = our client id) before use."),
 "V10.5.1": (PART, "No `nonce` sent with the GSI request; short ID-token lifetime and audience check limit replay. Add a nonce."),
 "V10.5.2": (PART, "Accounts are matched by verified email, not Google `sub`. Acceptable while email is verified; store `sub` with I-04.14 follow-up."),
 "V10.5.3": (OK, "Google library pins issuer `accounts.google.com`."), "V10.5.4": (OK, "`aud` = our client id."),
 "V10.5.5": (NA, "No back-channel logout."),
 "V11.1.1": (PART, "Rotation runbook for `SECRET_KEY` and others (`docs/runbooks/secret-rotation.md`, I-13.18); no formal key-lifecycle policy."),
 "V11.1.2": (PART, "Inventory is implicit (threat model assets list, runbook); write a crypto inventory table."),
 "V11.2.1": (OK, "bcrypt, PyJWT, hashlib/hmac/secrets, OpenSSL via nginx."),
 "V11.2.2": (OK, "JWT `kid` rotation and HMAC dual keys give key agility; password hashes carry a format prefix and are re-hashed on login (`needs_rehash`, B-023)."),
 "V11.2.3": (OK, "HMAC-SHA-256 with ≥ 256-bit keys (32+ chars enforced), sha256, bcrypt cost 12."),
 "V11.3.1": (NA, "No application-level encryption yet (chat field encryption I-13.19)."),
 "V11.3.2": (NA, "No application-level encryption yet."), "V11.3.3": (NA, "No application-level encryption yet."),
 "V11.4.1": (PART, "SHA-256/HMAC for security uses. SHA-1 only for the leaked-password blocklist lookup (non-security use, matches the HIBP format)."),
 "V11.4.2": (OK, "bcrypt cost 12."), "V11.4.3": (OK, "SHA-256 only."), "V11.4.4": (NA, "No keys derived from passwords."),
 "V11.5.1": (OK, "`secrets` for tokens and refresh secrets; ULID ids use `os.urandom` (`util/ulid.py`) and are not relied on as secrets."),
 "V11.6.1": (NA, "No public-key crypto of our own (DKIM keys generated by OpenDKIM, 2048-bit RSA)."),
 "V12.1.2": (PART, "nginx default cipher list; set an explicit Mozilla-intermediate `ssl_ciphers` in the production proxy config."),
 "V12.1.3": (NA, "No mTLS."),
 "V12.2.1": (OK, "HTTPS only in production; HSTS; SPA and API refuse plain HTTP behind the proxy."),
 "V12.2.2": (PART, "Local proxy uses a self-made localhost certificate; publicly trusted certificates are set up at first deploy."),
 "V12.3.1": (PART, "Outbound SMTP/IMAP use TLS (STARTTLS/SSL config). Mongo and Redis now require credentials (B-028) but stay plain on the private compose network; production TLS (`tls=true`, `rediss://`) is documented in `docs/local-development.md`, not yet deployed."),
 "V12.3.2": (OK, "Python `requests`/`smtplib`/`imaplib` verify certificates by default (no `verify=False`)."),
 "V12.3.3": (PART, "API ↔ events ↔ Mongo/Redis authenticated but plain on the internal network; TLS is a production deployment item (B-028)."),
 "V12.3.4": (PART, "Same as V12.3.3: no internal certificates yet (B-028)."),
 "V13.1.1": (PART, "Services and external dependencies listed in `docs/local-development.md` and the threat model data-flow diagram; no outbound allowlist document."),
 "V13.2.1": (OK, "Mongo runs with `--auth` (app user `coresync`) and Redis with `requirepass`; every service connects with credentials from its environment (B-028, 2026-12-02)."),
 "V13.2.2": (OK, "Containers run as non-root; the app's Mongo user has `readWrite` on its own database only, root is kept for admin work (`mongo/initdb/10-app-user.js`, B-028)."),
 "V13.2.3": (OK, "Compose ships local-only `local-…-change-me` passwords; the API refuses them (and warns on credential-less URIs) outside dev mode (`config._validate_data_stores`, B-028)."),
 "V13.2.4": (PART, "Outbound hosts are fixed in code/config; no egress allowlist enforced at the network level."),
 "V13.2.5": (PART, "As V13.2.4."),
 "V13.3.1": (PART, "Secrets in environment variables / `.env` (git-ignored, gitleaks in `make check`); no vault. Accepted for beta; revisit at production hosting."),
 "V13.3.2": (PART, "Each container gets only its env vars, but the API, worker and events share `SECRET_KEY`."),
 "V13.4.1": (OK, "Images built from `COPY` of build output; `.dockerignore` excludes `.git`."),
 "V13.4.2": (OK, "`DEV_MODE`/`DEBUG` false by default; leaked/default keys refused at start-up."),
 "V13.4.3": (OK, "nginx `autoindex` off (default); Flask serves no directories."),
 "V13.4.4": (OK, "Flask doesn't route TRACE; nginx returns 405."),
 "V13.4.5": (OK, "`/dev/emails` only registered in dev mode; `/metrics` off unless `METRICS_ENABLED` and kept off the public proxy (`util/metrics.py`); no public API docs endpoint."),
 "V14.1.1": (PART, "Assets and personal data listed in the threat model and the privacy docs (`docs/privacy/`); no formal classification levels."),
 "V14.1.2": (PART, "Retention (I-13.12), redaction (A18) and export exist per data type, but there are no written protection levels."),
 "V14.2.1": (PART, "Credentials and tokens in headers/body. Email links carry one-time tokens in the URL (unavoidable: single use, short TTL; the SPA's `strict-origin-when-cross-origin` keeps the query out of cross-origin referrers; unsubscribe pages send `no-referrer`)."),
 "V14.2.2": (OK, "API answers `Cache-Control: no-store` by default (B-021, 2026-12-02)."),
 "V14.2.3": (OK, "No third-party trackers; analytics are first-party and consent-gated. Exceptions: the Google Maps embed on the landing page (B-016, consent fix pending) and \"Locate me\" sending coordinates to OpenStreetMap Nominatim when the user clicks it (removed by I-05.19)."),
 "V14.2.4": (PART, "Controls exist (retention jobs, deletion ledger, log redaction) but are not tied to written protection levels (V14.1.2)."),
 "V14.3.1": (OK, "Logout clears memory, offline profile and PWA caches (`clearOfflineData`) for the SPA origin; `/auth/logout` and `/auth/logout-all` send `Clear-Site-Data: \"cache\", \"storage\"` for the API origin (B-029, 2026-12-02)."),
 "V14.3.2": (OK, "`Cache-Control: no-store` on API responses (B-021)."),
 "V14.3.3": (PART, "localStorage holds a session hint, theme, sidebar state, the weekly review draft and a minimal offline profile (`_id`, name) for PWA. No tokens. Offline profile is personal data → accepted, cleared on logout (A19)."),
 "V15.1.1": (PART, "`make audit`/`pip-audit`/`npm audit` + Trivy in `make image-scan`; no written remediation time frames → add to the security runbook."),
 "V15.1.2": (OK, "SBOM via Trivy (`make image-scan`, I-12.17); hashed Python locks; npm lockfile."),
 "V15.1.3": (PART, "Heavy operations known (report build, export ZIP, SSE streams, matching later) and rate-limited, but not listed in one document."),
 "V15.2.1": (PART, "Scans are clean as of 2026-12-02; without written time frames this can't be fully verified (V15.1.1)."),
 "V15.2.2": (OK, "Export rate-limited; SSE caps per user/IP (I-08.10); report capped by data size; heavy jobs on the worker."),
 "V15.2.3": (OK, "Dev-only routes off in production; Facebook login off unless configured; test fixtures not in images."),
 "V15.3.1": (OK, "Serializers allowlist output fields (no password hash, tokens, internal flags)."),
 "V15.3.2": (PART, "`requests` follows redirects by default on the two Facebook/Google calls (fixed hosts). Set `allow_redirects=False`."),
 "V15.3.3": (OK, "`PROTECTED_CREATE_FIELDS` + Pydantic update models (A10)."),
 "V15.3.4": (OK, "`ProxyFix` with one trusted hop only when `TRUST_PROXY`; rate limits use `remote_addr` after it."),
 "V15.3.5": (OK, "Pydantic types bodies; ids used before the model is built are type-checked first (`body_id`, B-027, 2026-12-02); reorder/focus lists check `isinstance(str)`."),
 "V15.3.6": (OK, "No merging of untrusted objects into prototypes; JSON from the API is read, not deep-merged."),
 "V15.3.7": (OK, "Values read from one source (JSON body or query) per field; Flask `args.get` takes the first value."),
 "V16.1.1": (PART, "Logging described in `util/logging_setup.py` and `docs/runbooks/`; no single log inventory."),
 "V16.2.1": (OK, "JSON logs with UTC timestamp, request id, route, method, status, pseudonymous user hash."),
 "V16.2.2": (OK, "UTC ISO-8601 timestamps; container hosts use NTP."),
 "V16.2.3": (OK, "stdout only, collected by Docker."),
 "V16.2.4": (OK, "One JSON line per event."), "V16.2.5": (OK, "Redaction filter removes emails, tokens, passwords (A18)."),
 "V16.3.1": (OK, "`coresync.security` events `login_succeeded/failed/throttled` with method (B-021 fix, 2026-12-02); refresh-token replay logged."),
 "V16.3.2": (OK, "`authz_denied` logged by `token_required`; admin gate 403s in the access log."),
 "V16.3.3": (PART, "Validation failures are visible as 400s in the access log; no dedicated events for CSP/ALTCHA failures beyond CSP reports (I-13.03)."),
 "V16.3.4": (OK, "Unhandled exceptions logged and stored in `error_events` (I-12.x); SMTP failures logged per delivery."),
 "V16.4.1": (OK, "JSON encoder escapes control characters, so user input can't forge log lines."),
 "V16.4.2": (PART, "Logs live on the host/Docker; access limited to server admins; no tamper protection."),
 "V16.4.3": (PART, "Logs stay with Docker on the same host (the monitoring profile has metrics only) → ship to a separate system at production hosting."),
 "V16.5.1": (OK, "Generic 500 body with an error id; no stack traces (I-12.x)."),
 "V16.5.2": (OK, "Rate limiter fails open (documented), SMTP failures retried by the worker, Google verification errors → 401."),
 "V16.5.3": (OK, "Errors abort the request; nothing is committed after a failure in auth flows."),
}
reqs = json.load(open(SRC))["requirements"]
rows, counts, missing = [], {OK: 0, PART: 0, GAP: 0, NA: 0}, []
chap = sec = None
out = []
for r in reqs:
    if r["L"] == "3":
        continue
    rid = r["req_id"]
    status, ev = REQ.get(rid) or SECTION.get(r["section_id"]) or (None, None)
    if status is None:
        missing.append(rid); continue
    counts[status] += 1
    if r["chapter_id"] != chap:
        chap = r["chapter_id"]; out += ["", f"## {chap} {r['chapter_name']}"]
    if r["section_id"] != sec:
        sec = r["section_id"]; out += ["", f"### {sec} {r['section_name']}", "", "| ID | L | Requirement | Status | Evidence / gap |", "|----|---|-------------|--------|----------------|"]
    desc = r["req_description"].replace("|", "\\|").replace("\n", " ")
    if desc.startswith("Verify that "):
        desc = desc[12].upper() + desc[13:]
    if len(desc) > 160:
        desc = desc[:157].rsplit(" ", 1)[0] + "…"
    out.append(f"| {rid} | {r['L']} | {desc} | {status} | {ev} |")
if missing:
    sys.exit("unassessed: " + ", ".join(missing))
total = sum(counts.values())
head = f"""# OWASP ASVS 5.0 Level 2 self-assessment

I-13.15, plans/13 §13.4. **Assessed:** 2026-12-02; **reviewed** 2026-12-02 (every cited control re-checked against the code; owner delegated the review) against ASVS **5.0.0** (official `…_en.flat.json` from
github.com/OWASP/ASVS), every Level 1 and Level 2 requirement ({total}). Input: the threat model
(`docs/security/threat-model.md`) and the code. Re-run with every major feature (social, billing, public API)
and at least yearly; requirement texts are shortened, the ASVS document is authoritative.

Status: ✅ met (evidence cited) · 🟨 partial · ❌ gap · N/A feature not present. Every 🟨/❌ names its tracking
item: a bug `B-NNN` (plans/…/Bugs) or a planned task `I-xx.yy`.

**Summary:** ✅ {counts[OK]} · 🟨 {counts[PART]} · ❌ {counts[GAP]} · N/A {counts[NA]}.

## Gaps and where they're tracked

| Gap | ASVS | Tracked in |
|-----|------|------------|
| API responses cacheable by browsers/proxies | V14.2.2, V14.3.2 | **B-021** ✅ fixed 2026-12-02 |
| Logins / denied access not logged as security events | V16.3.1, V16.3.2 | **B-021** ✅ fixed 2026-12-02 (same commit) |
| Access JWT without `aud` / type claim | V9.2.2–4 | **B-022** ✅ fixed 2026-12-02 |
| Passwords capped at 72 bytes (~36 Cyrillic characters) | V6.2.8, V6.2.9 | **B-023** ✅ fixed 2026-12-02 |
| Refresh cookie without `__Secure-` / `__Host-` prefix | V3.3.1, V3.3.3 | **B-024** ✅ fixed 2026-12-02 (`__Secure-`; `__Host-` declined to keep `Path=/auth`) |
| No session inactivity timeout | V7.1.1, V7.3.1 | **B-025** closed: accepted by owner decision 2026-12-02 (threat model A23) |
| No product-specific password word list | V6.1.2, V6.2.11 | **B-026** ✅ fixed 2026-12-02 |
| JSON-body ids reach Mongo filters before a type check | V1.2.4, V15.3.5 | **B-027** ✅ fixed 2026-12-02 |
| Mongo/Redis without auth or TLS on the internal network | V12.3.x, V13.2.x | **B-028** ✅ auth fixed 2026-12-02; TLS documented for production (V12.3.x stays 🟨) |
| No `Clear-Site-Data` on logout | V14.3.1 | **B-029** ✅ fixed 2026-12-02 |
| No MFA (users, then required for staff) | V6.3.3, V6.4.4, V6.5 | I-13.04, I-13.05 |
| No re-authentication for email change / ending sessions | V7.5.1, V7.5.2 | I-13.06 (+ I-07.08) |
| Admins can't end a user's sessions; no admin audit log | V7.4.5 | I-07.10 |
| Authorization matrix and field rules undocumented | V8.1.1, V8.1.2 | I-07.02, I-07.09 |
| Per-user quotas on CRUD | V2.3.2, V2.4.1 | I-07.06 |
| Smaller documentation gaps (limits list, log inventory, crypto inventory, data classification, remediation time frames, outbound allowlist) | V2.1.2–3, V11.1.x, V13.1.1, V14.1.x, V15.1.1/3, V16.1.1 | follow-up doc pass with I-12.20 runbooks review |
| Accepted for beta: secrets in env vars (no vault), logs on the same host, no Mongo transactions for multi-document writes, no Google `nonce`, `requests` following redirects on fixed hosts | V13.3.1, V16.4.3, V2.3.3, V10.5.1, V15.3.2 | revisit at production hosting |
"""
open(OUT, "w").write(head + "\n".join(out) + "\n")
print(counts, total)
