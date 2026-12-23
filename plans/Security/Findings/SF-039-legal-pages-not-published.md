# SF-039 · No privacy policy, terms or cookie notice published: sign-up and re-consent point to documents that don't exist

| Field | Value |
|-------|-------|
| **ID** | SF-039 |
| **Type** | Privacy finding |
| **Status** | ✅ Fixed |
| **Severity** | High |
| **Fix now** | —: closed |
| **Area** | Privacy · transparency / Frontend · legal pages |
| **Found in** | SR-23 (manual walkthrough + code review) |
| **Reference** | GDPR Art. 7(2), 12, 13, 14; LSSI art. 10, 22.2; LOPDGDD art. 11; EU AI Act Art. 50 |
| **Related tasks** | SR-23, E-13.01, E-13.02, E-13.03, I-13.10 |
| **Owner** | Claude (review pass) |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Fixed · ⚪ Accepted (risk accepted / false positive, with rationale below). Tick each step when it's finished and merged locally; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Confirmed (PoC / failing test / config evidence)
- [x] 2. Fix (or decision recorded for ⚪)
- [x] 3. Regression test
- [x] 4. Retested, docs/plans updated (ASVS sheet, RoPA, threat model as relevant), finding closed

### Resume notes

- Fixed in 963eea1 (`[SF-039]`). Texts are generic and written from the SR-01/21/22 inventories; a lawyer's review remains a separate task (E-13.01/E-13.02, not part of this finding).
- Decision (owner, REPORT.md §3): Fix, blocks launch: E-13.01, E-13.02, E-13.03 with legal review.
- Filed. Blocks public launch. Document work with legal review (E-13.01/02), then publish and wire versions (E-13.03).

## Description

Sign-up asks users to switch on “I agree to the Terms and Conditions and the Privacy Policy”, without a link. The re-consent modal links `/terms` and `/privacy`, but the SPA has no such routes (they render NotFound), there is no static page, and no cookie notice exists. Consent records store versions `YYYY-MM` of documents that were never published.

## Impact

Users give consent and accept terms they can't read: the Art. 13 information duty isn't met at collection, consent to special-category matching isn't “informed” (Art. 7, 9(2)(a)), and the recorded versions prove acceptance of nothing. Under the README severity table a legal breach of GDPR basics is High. It also leaves unstated what SR-21/22 found must be disclosed: pseudonymous analytics (`sessionStorage` id without consent), the Google Maps and GSI transfers, retention periods, rights and contact.

## Steps to reproduce / evidence

1. `frontend/coresync/src/App.js` routes: no `/privacy`, `/terms`, `/cookies`; `*` → `NotFound`.
2. `components/ReConsent.js` 11–12: `href: '/terms'`, `href: '/privacy'`.
3. `locales/en/auth.json` `signup.terms`; `Signup.js` 198–205 (switch, no link).
4. `frontend/coresync/public/`: only `security.html`.
5. E-13.01/E-13.02/E-13.03 ⬜ Not started.

## Expected

Published, versioned privacy policy, terms and cookie notice in en/ru/es, linked from sign-up, re-consent, the footer and Settings, matching the SR-21/22 inventories.

## Analysis

Content inputs: `inventory/data-map.md` (processing, recipients), `docs/privacy/retention.md`, SR-22 third-party table, SR-21 field table. Wiring exists (I-13.10 versions, ReConsent). Also add just-in-time notices where values/goals are first entered (values can reveal special-category data), which SR-23 found missing.

## Fix

- `/privacy`, `/terms`, `/cookies`: Markdown per language in `frontend/coresync/src/legal/content/{en,ru,es}/`, rendered at build time by the help-center pipeline (`legal/pages.js`, `routes/Legal.js`); page titles, version line; linked from the footer, Settings › Social & privacy, sign-up (below the agreement switch) and re-consent.
- Versions: `LEGAL_VERSIONS` = server `DEFAULT_VERSIONS` terms/privacy `YYYY-MM` (a test reads `consents.py`); users who accepted the unpublished `YYYY-MM` texts are asked once through ReConsent.
- Cookie consent: `privacy/cookieConsent.js` + `components/CookieConsent.js` (non-modal, Accept all / Reject all / Choose, equal weight, nothing optional before a choice, stored with version + timestamp, reopened from "Cookie settings"). Categories: statistics (`coreSyncAnonId` only stored with consent, removed on withdrawal) and external media (Google Maps, SF-038).
- Content covers what SR-21/22 found must be disclosed: processors, Google transfers (DPF/SCCs), retention, rights incl. restriction/objection by email, AEPD, session analytics id, AI in-house, 16+.
- Not done here: just-in-time notice where values/goals are first written (recommendation, separate small task).
- Evidence: frontend 1156 tests (new `__tests__/legal/legal.test.js`: every doc in every language, same section count, links resolve, versions match the server, banner, Maps gating, footer), backend 2066; live check on the rebuilt web image: no third-party request before a choice, pages render in en/ru/es, no console/CSP errors.

## Acceptance criteria

- [x] `/privacy`, `/terms`, `/cookies` live in all three languages; links from sign-up and re-consent work
- [x] `CONSENT_VERSIONS` matches the published versions
