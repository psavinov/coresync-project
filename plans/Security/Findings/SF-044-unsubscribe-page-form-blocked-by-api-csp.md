# SF-044 · The unsubscribe confirmation page's button is blocked by the API's own CSP (`form-action 'none'`)

| Field | Value |
|-------|-------|
| **ID** | SF-044 |
| **Type** | Privacy finding |
| **Status** | ✅ Fixed |
| **Severity** | Low |
| **Fix now** | Yes: backend change in the repo |
| **Area** | Backend · email / security headers |
| **Found in** | Follow-up review (manual code and config review of `main` at 2a9ca34) |
| **Reference** | GDPR Art. 7(3), 21(2)-(3); LSSI Art. 22.1; RFC 8058 |
| **Related tasks** | SR-09, SR-14, SR-23, I-11.09, I-13.01 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Fixed · ⚪ Accepted (risk accepted / false positive, with rationale below). Tick each step when it's finished and merged locally; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Confirmed (PoC / failing test / config evidence)
- [x] 2. Fix (or decision recorded for ⚪)
- [x] 3. Regression test
- [x] 4. Retested, docs/plans updated (ASVS sheet, RoPA, threat model as relevant), finding closed

### Resume notes

- Found by reading the code and headers; **not yet tried in a browser** (step 1). First step: open a real unsubscribe link from Mailpit in Chrome/Firefox and press the button; the console should show a `form-action` violation.
- Confirmed and fixed in `b064ea1`. Confirmed with a scratch Playwright script (Chromium, Firefox, WebKit) against the app served locally: before the fix the button click never navigated (form-action blocked); after it, all three show "You're unsubscribed" and the preference is stored. The page now sends its own CSP (`default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'`), unit test on the header. No committed E2E spec: the browser check was a one-off script.

## Description

`GET /email/unsubscribe?t=…` (`controller/unsubscribe_controller.py`) answers an HTML page with `<form method="post" action="?t=…">` and an "Unsubscribe" button. `util/security_headers.py` adds `Content-Security-Policy: default-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'` to every API response that doesn't set its own, and this page sets none. `form-action 'none'` makes browsers refuse to submit any form on the page.

## Impact

A person who clicks the unsubscribe link in the mail body (instead of the mail client's one-click button, which POSTs directly and works) sees the confirmation page, presses the button and nothing happens: the opt-out silently fails. Withdrawing consent must be as easy as giving it. No data exposure. Low.

## Steps to reproduce / evidence

1. `curl -si "http://localhost:8000/email/unsubscribe?t=<valid token>"` → 200 HTML with a POST form, and the header `content-security-policy: … form-action 'none'` (the same header is in `backend/test/contract/api-contract.json`).
2. `backend/test/test_unsubscribe.py` posts with the test client, so no test runs the page in a browser; there is no E2E spec for it.

## Expected

The button unsubscribes. The page keeps a strict policy: `default-src 'none'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'` (plus `style-src 'unsafe-inline'` only if the inline style attribute is kept).

## Analysis

`_page()` returns its own header dict; add the page-specific CSP there (`setdefault` in `security_headers` then leaves it alone). The inline `style="…"` on `<body>` is also blocked by `default-src 'none'` today (cosmetic). Add a Playwright case: open the link from Mailpit, press the button, check the preference changed.

## Acceptance criteria

- [x] Pressing the button in Chromium, Firefox and WebKit unsubscribes (one-off Playwright run, not a committed E2E spec)
- [x] The page's CSP still forbids scripts, framing and foreign form targets (unit test on the header)
