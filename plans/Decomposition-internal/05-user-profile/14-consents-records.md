# I-05.14 · `consents` records and API

| Field | Value |
|-------|-------|
| **ID** | I-05.14 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.75 d |
| **Depends on** | I-05.01 |
| **Source** | [`05-user-profile.md`](../../05-user-profile.md) §5.4–5.5, 13 §13.1 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `consents {user_id, kind, version, granted, at, ip_hash}` (append-only)
- [x] 2. `GET/POST /users/{id}/consents`; withdrawing matching sets `discoverable=false` and purges candidates (hook)
- [x] 3. Tests
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done: `backend/src/auth/consents.py` — append-only `consents {_id, user_id, kind, version, granted, at, ip_hash (HMAC), source}`; kinds `terms`, `privacy`, `marketing`, `matching_values`, `analytics` (the last two were added for plans 13/14). `record_consent()` always stores the server's current version (`DEFAULT_VERSIONS`, override `CONSENT_VERSIONS` JSON); `current_consents()` = latest per kind.
- API: `GET /users/<id>/consents` → `{current, versions, history}`; `POST {kind, granted, source?}` (201). Terms/privacy can't be withdrawn (400). Side effects: marketing mirrors `users.subscribed_to_news`; matching_values updates `profiles.social.consent_matching_values` and, on withdrawal, sets `discoverable=false` + runs `ON_WITHDRAW` hooks (`purge_match_candidates` on `match_candidates`; plan 6 can register more with `@on_withdraw(kind)`).
- Migration `0009_consents_indexes` (`user_id, kind, at`). Tests: `backend/test/test_consents.py`.
- Left for others: 18+ check for matching consent (I-13.11 / I-06.04), consent cleanup on account deletion (I-05.09), sign-up records + re-consent (I-13.10).

## Value

Every consent (terms, marketing, matching on values) is recorded with version and time, as GDPR requires.

## Acceptance criteria

- [x] Full audit trail per kind (`test_full_audit_trail_per_kind`: append-only, newest-first history, current state per kind)

