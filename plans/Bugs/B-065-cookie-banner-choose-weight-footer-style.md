# B-065 · Cookie banner "Choose" less prominent; footer "Cookie settings" styled unlike other links

| Field | Value |
|-------|-------|
| **ID** | B-065 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S4 Trivial |
| **Area** | Frontend · cookie banner, landing footer |
| **Found in** | / (PUB-010, visual check) |
| **Related tasks** | B-038, I-13.04 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Found by the automated test-plan run (Playwright against the `coresync-e2e` stack).
- Fixed. CookieConsent: Choose/Save use variant primary like Reject/Accept. Footer: content inside a Bootstrap .container (page inset); 'Cookie settings' button inherits the font and uses the link colour, no underline (inline style: app CSS is at the 35 KB gzip budget with 6 bytes left). Testplan PUB-010 + new PUB-010b (same computed font/decoration/colour as the links, inset at 375/1280) pass. Landing visual baselines change: re-record in B-067.


## Description

The banner's three buttons should have equal weight; "Choose" is outlined while Reject/Accept are solid. In the footer, "Cookie settings" (a button) is larger and underlined while the other links are small, and the links sit flush to the left edge (~10 px).

## Steps to reproduce

1. Open / in a new private window; look at the banner.
2. Scroll to the footer at 1280 px.

## Expected

Reject all, Accept all, Choose look the same (PUB-010); footer items share one style and the page's inset.

## Actual

Classes `btn-primary` ×2 vs `btn-outline-primary`. Footer: "Cookie settings" ≈ 15 px underlined vs ≈ 12 px links; first link at x≈10 px. Screenshot: frontend/coresync/e2e/.results-visual/screens-landing-en-1280/landing-actual.png.

## Analysis

Same variant for all three banner buttons; style the footer button as a link (`btn-link p-0` + footer font size) and put the footer list inside the container.

## Acceptance criteria

- [x] Three banner buttons share one style
- [x] Footer items aligned and uniform at 375/1280
