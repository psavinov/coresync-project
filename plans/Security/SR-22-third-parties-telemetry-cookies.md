# SR-22 · Third parties, telemetry, cookies and international transfers

| Field | Value |
|-------|-------|
| **ID** | SR-22 |
| **Type** | Review |
| **Status** | ✅ Done |
| **Phase** | P5 · Data privacy (GDPR) |
| **Estimate** | 0.5 d |
| **Depends on** | SR-01 |
| **Standards** | GDPR Art. 28, 44–49; ePrivacy / Spanish LSSI art. 22.2 |
| **Related tasks** | plan 14, B-016, I-13.10 |
| **Owner** | Claude (review pass) |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Scope confirmed: code paths, routes and data listed
- [x] 2. Review checklist walked (every item ticked or marked N/A with a reason)
- [x] 3. Suspected issues verified (PoC, test or config evidence)
- [x] 4. Findings filed as `Findings/SF-NNN-*.md` and listed below
- [x] 5. Summary written, outputs saved, review marked ✅

### Resume notes

- **Update:** "open" below means at the time of this review. Now: fixed: SF-037, SF-038, SF-039; open: SF-035.
- Done. SF-037, SF-038 open (SF-038 = B-016, owner kept the embed; needs ⚪ or a fix in SR-25). Disclosure gaps go to SF-039.

## Objective

No personal data reaches a third party without a contract, a basis, and (where needed) consent, and the browser doesn't call out before consent.

## Scope

**In:**

- Analytics, feature flags, error tracking, Google (sign-in, maps, fonts), Stripe, email/push providers, AI provider, Nominatim, CDN

**Out:** see README rules of engagement.

## Review checklist

- [x] Network capture of a fresh visitor → Playwright, clean Chromium profile, local `web` image (`scans/sr22/`): `/` and `/?login=1` make 17 requests to Google Maps/Fonts through the Contact map frame before any interaction → **SF-038** (B-016). `/help`, `/accessibility`: no third-party requests. GSI only loads on sign-in/sign-up/re-auth screens (not in this build: no client id configured)
- [x] Cookies and storage inventory → [`inventory/third-parties.md`](inventory/third-parties.md): one cookie (refresh, strictly necessary); UI/session keys strictly necessary; `coreSyncAnonId` (sessionStorage, aggregate analytics) is not strictly necessary → consent or a documented exemption. No banner or notice exists at all → SF-039
- [x] Analytics/error reports → props schema-checked (no free text/identifiers), no actor without consent, HMAC actor with rotating salt, IP not stored; errors keep only a hashed user, URLs cut to origin + path
- [x] Processors → no third-party SDKs; processors (SMTP relay, S3, hosting) are deployment-specific and have no DPA yet (E-13.04) nor RoPA entries (SF-035); Google transfers not disclosed (SF-039)
- [x] Fonts/icons/scripts → self-hosted (Vite bundle, Lucide); only the Maps frame pulls Google Fonts
- [x] Consent withdrawal → marketing, matching and AI withdrawals stop processing and delete what they should; analytics withdrawal stops identified events but keeps past events linked until the salt expires → **SF-037**

## Method & tools

browser devtools HAR on a clean profile, cookie scanner (local)

## Outputs

- Third-party request, cookie and storage inventory: [`inventory/third-parties.md`](inventory/third-parties.md); capture: `scans/sr22/`
- Findings filed: SF-037, SF-038

## Findings

| ID | Finding | Severity | Status |
|----|---------|----------|--------|
| [SF-037](Findings/SF-037-analytics-withdrawal-keeps-identified-events.md) | Analytics withdrawal keeps already-linked events | Low | ⬜ Open |
| [SF-038](Findings/SF-038-landing-google-maps-before-consent.md) | Landing page embeds Google Maps before consent (B-016) | Low | ⬜ Open |

## Summary

**Covered:** live clean-profile capture of the public pages, every external host in the frontend code and CSP,
server-side outbound calls, cookies and web storage, analytics and error-report contents, processor status,
consent withdrawal side effects.

**Solid:** no third-party analytics, tag manager, error SDK or CDN; fonts and icons self-hosted; a single
strictly necessary cookie; GSI loaded only where sign-in happens (I-04.26); analytics without consent are
actor-free.

**Open:** SF-038 (Maps, owner decision pending formal acceptance), SF-037. Disclosure of all of the above depends
on the legal pages (SF-039). Not checked: production hosting/relay regions (unknown until deployment) and the
native apps' network traffic.

## Acceptance criteria

- [x] Every checklist item is ticked or N/A with a reason
- [x] Every confirmed issue has an SF file; no finding lives only in notes
- [x] Outputs saved and linked above
