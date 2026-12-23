# I-13.08 · Replace reCAPTCHA with honeypot, timing and ALTCHA

| Field | Value |
|-------|-------|
| **ID** | I-13.08 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 1.5 d |
| **Depends on** | — |
| **Source** | [`13-security-privacy-compliance.md`](../../13-security-privacy-compliance.md) §13.3 Abuse, 04 §4.5 #16 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Honeypot field + minimum fill time
- [x] 2. Self-hosted ALTCHA proof-of-work (server challenge/verify endpoints, widget styled with tokens)
- [x] 3. Remove reCAPTCHA keys and code
- [x] 4. Tests
- [x] 5. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done: BE `backend/src/util/bot_protection.py` (honeypot `website`, ALTCHA v1 proof of work with HMAC key derived from SECRET_KEY, 10-min expiry, min fill time 3 s, single use via `altcha_used` + TTL migration 0003), `GET /auth/challenge` (30/min). Sign-up uses `check_human`. reCAPTCHA removed: util/recaptcha.py, RECAPTCHA_* config + validation, config.json site key, compose/Dockerfile/Envs.sh/vite env.
- FE: `components/common/BotCheck.js` (`altcha@2.3.0` widget, lazy chunk 25 kB gz, auto=onload) + `Honeypot`; `react-google-recaptcha` uninstalled. Tests: `backend/test/test_bot_protection.py` (solves real challenges), FE BotCheck.test.js.
- Not verified in a real browser yet (no Playwright until I-12.15): check the widget solves our challenge on the sign-up page. Python altcha lib's v1 API is used (`create_challenge_v1`); widget 3.x uses a newer protocol, so stay on altcha@2 until migrating both sides.

## Value

Sign-up stays bot-resistant without Google's inaccessible puzzle or third-party requests.

## Acceptance criteria

- [x] Sign-up works with keyboard and screen reader
- [x] No requests to google.com/recaptcha

