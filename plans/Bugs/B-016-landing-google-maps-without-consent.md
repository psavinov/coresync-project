# B-016 · Landing page loads Google Maps for every visitor, without consent

| Field | Value |
|-------|-------|
| **ID** | B-016 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S3 Minor |
| **Area** | Frontend · landing / Contact (privacy) |
| **Found in** | `components/Contact.js` (Google Maps iframe) |
| **Related tasks** | I-13.02, I-13.04 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Done with SF-039 (963eea1): click-to-load placeholder + "Open in Google Maps" link; the frame loads only with consent to external media (cookie choice).
_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Seen in the E2E network log (I-12.15): ~10 requests to `maps.googleapis.com` on every landing visit.
- Owner decision: keep the embed as is for now. Options offered: click-to-load placeholder, address + "Open in Google Maps" link only, self-hosted static image + link. Revisit with I-13.02 (CSP will need `frame-src https://www.google.com` or the embed removed) and the privacy policy (I-13.04).
- (I-13.02): the CSP allows the embed explicitly (`frame-src https://www.google.com/maps/embed`, commented in `src/security/headers.js`). Dropping the embed later = remove that entry. Still blocked on the I-13.04 consent decision.

## Description

The Contact section embeds a Google Maps iframe with no `loading="lazy"` and no consent, so every landing visit sends the visitor's IP to Google and may set Google cookies. Elsewhere the app avoids third parties (self-hosted fonts, in-house ALTCHA). The CSP from I-13.02 would also block it.

## Steps to reproduce

1. Open http://localhost:3000/ with DevTools → Network.

## Expected

No third-party requests until the visitor asks for the map.

## Actual

`google.com/maps/embed` + `maps.googleapis.com` scripts load immediately.

## Analysis

Replace the iframe with a static map image (self-hosted) plus a "Open in Google Maps" link, or a click-to-load placeholder. Decide with the owner (privacy policy wording, I-13.04).

## Acceptance criteria

- [x] Landing makes no request to Google until the visitor opts in
