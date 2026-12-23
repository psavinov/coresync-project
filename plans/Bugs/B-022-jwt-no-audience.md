# B-022 · Access JWT has no audience or type claim; API and events service accept the same token

| Field | Value |
|-------|-------|
| **ID** | B-022 |
| **Type** | Bug |
| **Status** | ✅ Fixed |
| **Severity** | S3 Minor |
| **Area** | Backend · auth tokens (`auth/tokens.py`) |
| **Found in** | I-13.15 ASVS L2 self-assessment |
| **Related tasks** | I-13.15, I-15.09 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Found in the I-13.15 ASVS L2 self-assessment (`docs/security/asvs-l2.md`).
- Fixed. `auth/tokens.issue_token` adds `aud: coresync-api` and `token_use: access`; `_decode` (used by `authenticate`, so API and events service alike) refuses another audience or type. Pre-B-022 tokens (neither claim) are accepted until `LEGACY_ACCESS_TOKENS_UNTIL` =, then refused; delete that branch after the date. Future token kinds (I-15.09 mobile refresh, links) must use their own `aud`.
- Regression: `test/test_token_audience.py` (10 cases incl. the events stream and the legacy cutoff); test helpers `make_token` now issue `aud`/`token_use`. ASVS V9.2.2–4 → ✅ (`docs/security/asvs-l2.md` regenerated: ✅ 125 · 🟨 53 · ❌ 3).

## Description

Tokens carry `iss/sub/exp/ver/sid/kid` only. Any future JWT signed with `SECRET_KEY` (mobile refresh, links) could be confused with an access token.

## Steps to reproduce

1. Decode an access token: no `aud`, no `typ`.

## Expected

Access tokens have `aud` (e.g. `coresync-api`) and a `typ`/`token_use: access`; verifiers require them (accept tokens without them for one access-token lifetime during rollout).

## Actual

As described.

## Analysis

Add claims in `issue_token`, `audience=` in `jwt.decode`; events service verifies the same audience. ASVS V9.2.2–4.
