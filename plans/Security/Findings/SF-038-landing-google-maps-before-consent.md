# SF-038 · Landing page embeds Google Maps for every visitor before any consent

| Field | Value |
|-------|-------|
| **ID** | SF-038 |
| **Type** | Privacy finding |
| **Status** | ✅ Fixed |
| **Severity** | Low |
| **Fix now** | —: closed |
| **Area** | Frontend · landing / Privacy · third parties |
| **Found in** | SR-22 (code review; known as B-016) |
| **Reference** | LSSI art. 22.2, ePrivacy Art. 5(3), GDPR Art. 44–46; EDPB Guidelines 2/2023 |
| **Related tasks** | SR-22, B-016, I-13.02 |
| **Owner** | Claude (review pass) |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Fixed · ⚪ Accepted (risk accepted / false positive, with rationale below). Tick each step when it's finished and merged locally; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Confirmed (PoC / failing test / config evidence)
- [x] 2. Fix (or decision recorded for ⚪)
- [x] 3. Regression test
- [x] 4. Retested, docs/plans updated (ASVS sheet, RoPA, threat model as relevant), finding closed

### Resume notes

- Fixed with SF-039 (963eea1): the map loads only with consent to external media.
- Decision (owner, REPORT.md §3): Fix (static map + link) or accept: still to choose; the §3 proposal left both open.
- Filed so the decision is on the risk register. B-016 was kept as is by owner decision; SR-25 must record it as ⚪ with a review date or schedule the fix.

## Description

`frontend/coresync/src/components/Contact.js` renders a `https://www.google.com/maps/embed` iframe on `/`. It loads on every visit, with no click-to-load and no consent notice.

## Impact

Every anonymous visitor's IP, user agent and referrer go to Google (US transfer) and Google can set or read its own cookies in the frame, before any consent and with no cookie notice (SF-039). Nothing on our side is exposed. It's the only non-essential third-party request on public pages (GSI loads only on the sign-in, sign-up and re-auth screens). Low.

## Steps to reproduce / evidence

Live, clean Chromium profile against the local web image (`scans/sr22/`): `/` and `/?login=1` → 17 requests to `www.google.com/maps/embed`, `maps.gstatic.com`, `maps.googleapis.com` and `fonts.googleapis.com` before any interaction; no cookies or storage set by us. `/help`, `/accessibility`: none. Code: `Contact.js` line 26 (iframe); `routes/Landing.js` mounts `<Contact />`; CSP `frame-src` allows `https://www.google.com/maps/embed` (`src/security/headers.js`). B-016 (E2E run).

## Expected

No third-party request before consent on public pages: static map image or address + “Open in Google Maps” link, or click-to-load.

## Analysis

Options were offered in B-016. The smallest is replacing the iframe with a self-hosted static image and an outbound link, then dropping the `frame-src` entry.

## Fix

`components/Contact.js`: without the cookie choice's `media` category a placeholder explains that Google Maps sends the IP address to Google, with "Load the map" (records that consent) and an "Open in Google Maps" link. Live, clean profile on the rebuilt web image: 0 third-party requests on `/` before a choice; Google hosts only after "Load the map". Test: `legal.test.js` › loads Google Maps only with consent. CSP `frame-src` entry kept (needed once allowed).

## Acceptance criteria

- [x] No request to google.com on `/` in a clean-profile session (live check)
