# I-13.17 · security.txt and vulnerability disclosure policy

| Field | Value |
|-------|-------|
| **ID** | I-13.17 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.25 d |
| **Depends on** | — |
| **Source** | [`13-security-privacy-compliance.md`](../../13-security-privacy-compliance.md) §13.4 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `/.well-known/security.txt` (contact, expiry, policy)
- [x] 2. Disclosure policy page
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `frontend/coresync/public/.well-known/security.txt` (RFC 9116: Contact, Expires, Languages, Canonical, Policy) and `public/security.html` (static disclosure policy: how to report, do/don't, 90-day disclosure, safe harbour; EN only).
- **Owner action:** make sure `security.me` exists and is monitored; renew `Expires` yearly (the test fails within a year of expiry being passed).
- Test: `__tests__/util/securityTxt.test.js`.

## Value

Researchers know how to report a vulnerability responsibly.

## Acceptance criteria

- [x] File served by the frontend image (`public/` → nginx `try_files`)

