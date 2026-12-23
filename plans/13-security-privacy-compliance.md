# 13. Security, privacy & compliance plan

**Status:** technical part implemented; legal texts are drafted and need a lawyer; the DPIA, records of processing and contracts are pending · [tracker](Decomposition-internal/PROGRESS.md) · [external tracker](Decomposition-external/PROGRESS.md)

The text below is the original plan. "Today" and "current" describe the app before it was implemented.

> **Third-party services policy:** in-house and self-hosted open-source options are the default in this plan. Paid, free-tier or cloud services mentioned here are **last-resort alternatives only**: there's no need to implement them without the author's explicit consent. (Exceptions: the deployment platform choice in plan 0 §5, and Stripe for payments.)

**Why it's needed:** the code-level security work (plans 01–03) is done, but there's no **programme**: no legal documents, GDPR records, browser security headers (FE-17 is still open), MFA, supply-chain controls or incident process. The product stores sensitive personal data (values can reveal health, religion and family situation) and adds social matching (plan 6) and payments (plan 10). That raises the bar, and investors will ask during due diligence.

## 13.1 Legal documents & consent (before public launch)
- **Privacy policy** (GDPR Art. 13): controller (the company, Spain), purposes, legal bases (contract: core app; consent: matching on special-category data, marketing, analytics; legitimate interest: security), recipients and processors, transfers, retention, rights, DPO/contact, AEPD complaint right.
- **Terms of service** (+ terms of sale, plan 10), community guidelines (plan 6), cookie notice. The refresh cookie and the theme/language/session hint in local storage are strictly necessary; analytics consent is needed only if non-exempt analytics are used (plan 14).
- **Versioned consents** recorded in the `consents` collection (plan 5) with re-consent prompts when versions change; age gate (16+ to use the app under Spanish/EU rules for consent-based processing, 18+ for social features).
- Processor contracts (DPAs) with every vendor actually used: hosting, DB, Stripe, and any third-party service the author approves (email API, error tracking, analytics, LLM). The in-house defaults in plans 11, 12, 14 and 16 avoid most of these processors. Prefer EU regions and SCCs where data leaves the EU.

## 13.2 GDPR operations
- **Record of processing activities** (Art. 30) in `docs/compliance/` (a living document).
- **DPIA** (Art. 35) for the social matching feature (systematic processing of special-category data and profiling), done before plan 6 ships.
- **Data subject rights:** export (plan 5 `GET /users/{id}/export`), deletion (cascades to profiles, social data, avatars, Stripe customer, email provider suppression list, analytics user), rectification (settings), objection (marketing, matching consent withdrawal). SLA 30 days, mostly self-service.
- **Retention schedule:** inactive accounts warned at 18 months and deleted at 24 months; logs 30 days; action logs and reports as long as the account exists (history limits by role, plan 7); messages per plan 6; billing records per tax law.
- **Breach process:** detect → assess → notify the AEPD within 72 h if there's risk, and users if high risk. Templates and contact list in `infra/runbooks/security-incident.md`.

## 13.3 Application security hardening (remaining)

| Area | Action |
|------|--------|
| **Security headers** (FE-17) | On the SPA host and API: `Content-Security-Policy` (default-src 'self'; script-src 'self' + Google Identity + Stripe.js + hashes of the theme script (self-hosted ALTCHA needs no external origin; Google reCAPTCHA only until it's replaced); connect-src API, Sentry, Stripe; frame-src Google, Stripe; object-src 'none'; base-uri 'self'; frame-ancestors 'none'), `Strict-Transport-Security` (preload after verification), `X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy` (geolocation=(), camera=(), …), COOP/CORP. Start with CSP report-only and collect reports. |
| **MFA** | TOTP (authenticator apps) with recovery codes for all users (optional), **required for admin and moderator** roles (plan 7). Later: **passkeys / WebAuthn** as a passwordless option (great UX, phishing-resistant). |
| Passwords | **In-house** weak and breached password check at sign-up and change: `zxcvbn` strength estimation (open source, runs on FE and BE) plus a local blocklist of the most common leaked passwords (e.g. the top 1M from public lists, stored as hashes). The HIBP range API (free, k-anonymity) only with the author's consent. Keep bcrypt (cost reviewed yearly) or move to argon2id. |
| Account security | New-login notification email (plan 11), active sessions list with revoke (plan 5), lock risky actions (email or password change, delete) behind re-authentication. |
| Abuse | Replace reCAPTCHA v2 with **in-house protection**: honeypot field, minimum fill time, rate limits and the self-hosted **ALTCHA** proof-of-work widget (open source, accessible). Third-party CAPTCHAs (Turnstile, reCAPTCHA v3) only as a last resort with consent. Per-account and per-IP rate limits on social endpoints (plan 6); a local disposable-email domain blocklist (open list in the repo) for sign-up (optional). |
| Uploads (plan 5 avatars) | Presigned uploads with size/type limits, server-side re-encode (strips EXIF/GPS), malware-safe handling, random object keys, private bucket + signed URLs. |
| Supply chain | Renovate/Dependabot, `pip-audit`, `npm audit`, lockfiles enforced, Trivy image scans, SBOM per release (plan 12), pinned GitHub Actions by SHA, least-privilege CI tokens. |
| Secrets | Rotation schedule (JWT secret yearly with dual-key verification during rotation; provider keys on staff changes); no secrets in images or logs. |
| Data at rest | Managed DB encryption; field-level encryption (or at least a separate collection with stricter access) for chat messages and private notes if added. |

## 13.4 Verification
- **Threat model** (STRIDE) of the auth/session, social and billing flows, updated per major feature.
- **OWASP ASVS Level 2** checklist as the target for the web app; track gaps as issues.
- **In-house security testing first:** OWASP ZAP full scan against staging, an ASVS L2 self-assessment, peer review of the auth, billing and social code, plus `security.txt` and a simple vulnerability disclosure policy (security@coresync.me).
- An **external penetration test** (~€3–8k for a scoped web/API test) is a last-resort or investor-driven option and needs the author's explicit consent.
- Automated DAST (OWASP ZAP baseline) against staging in CI weekly.

## 13.5 Regulatory watch-list
- **EU Digital Services Act**: user-to-user communication (plan 6) means notice-and-action for illegal content, a contact point, transparent moderation and statements of reasons. Light obligations at our size, but they must exist.
- **EU AI Act**: if plan 16 (AI coach) ships, transparency obligations (users must know they're interacting with AI, AI-generated content labelled).
- **Accessibility**: the European Accessibility Act (applies to many B2C services since June 2025): plans 4 and 9 cover WCAG 2.2 AA, so publish an accessibility statement.
- **Consumer law** for subscriptions (plan 10): clear pricing with VAT, easy cancellation, withdrawal rights.

## 13.6 Phases & estimates

| Phase | Scope | Est. |
|-------|-------|------|
| 1 | Privacy policy, terms, cookie notice, consents wiring, age gate (with legal review) | 2 d dev + legal |
| 2 | Security headers + CSP (report-only → enforce) on SPA and API | 1.5 d |
| 3 | TOTP MFA + recovery codes (required for staff), re-auth for sensitive actions, breached-password check | 3 d |
| 4 | GDPR ops: RoPA, DPIA for social, retention jobs (via plan 12 jobs), deletion cascade completeness, breach runbook | 2 d |
| 5 | Replace reCAPTCHA with in-house protection + ALTCHA; zxcvbn + local breached-password list; upload hardening (with plan 5) | 2 d |
| 6 | Threat model, ASVS self-assessment, ZAP in CI, security.txt (external pentest only with the author's consent) | 2 d |
| 7 | (Later) passkeys | 3 d |
| **Total** | | **≈ 12–13 dev-days** (+ ~€1–3k legal review; optional external pentest €3–8k only with the author's consent) |
