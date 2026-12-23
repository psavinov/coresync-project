# SF-047 · Edge access log still records the calendar feed token on the legacy path and raw user ids on admin paths

| Field | Value |
|-------|-------|
| **ID** | SF-047 |
| **Type** | Privacy finding |
| **Status** | ✅ Fixed |
| **Severity** | Low |
| **Fix now** | Yes: proxy config in the repo |
| **Area** | Ops · logging |
| **Found in** | Follow-up review (manual code and config review of `main` at 2a9ca34) |
| **Reference** | ASVS V16.2.5, V14.2.1; CWE-532; GDPR Art. 5(1)(c) |
| **Related tasks** | SR-20, SF-001, I-15.01, I-15.08 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Fixed · ⚪ Accepted (risk accepted / false positive, with rationale below). Tick each step when it's finished and merged locally; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Confirmed (PoC / failing test / config evidence)
- [x] 2. Fix (or decision recorded for ⚪)
- [x] 3. Regression test
- [x] 4. Retested, docs/plans updated (ASVS sheet, RoPA, threat model as relevant), finding closed

### Resume notes

- Found by config review (regular expressions read, not run against a live stack).
- Fixed in `d205216`. The log map masks `/calendar|avatars|storage/<token>` with or without `/api/v1`, and `/api/v1/admin/users/<id>/…`. `test_proxy_log_mask.py` applies the map's regexes to every API route with a token or user id (fails on the old map); also checked on the real nginx image with curl. `retention.md` log row updated.

## Description

SF-001 masks URL credentials and user ids in the edge log with a `map` on `$uri` (`proxy/default.conf`): `^/api/v1/(calendar|avatars|storage)/` and `^/(api/v1/)?users/<id>`. Two paths fall outside it:

1. The calendar feed is registered as `/calendar/<token>.ics` and gets its `/api/v1` twin from `add_versioned_routes`; with `LEGACY_API_PATHS=alias` (the default until the sunset) the unprefixed path answers too. `GET /calendar/<token>.ics` is logged with the token in clear. Feed URLs issued before I-15.01 and any client that drops the prefix hit this path every poll.
2. Staff routes carry the target's id outside the masked prefix: `/api/v1/admin/users/<id>/roles|sessions|mfa|verification-email|entitlements`. These lines pair a raw user id with the staff member's IP address.

## Impact

The calendar token is a long-lived read credential for the user's schedule (action titles can be special-category data); anyone who can read container logs or their shipped copy (≤ 30 days) can read the feed until the user regenerates it. The admin lines weaken the "pseudonymous logs" claim in `docs/privacy/retention.md`. Needs log access: Low.

## Steps to reproduce / evidence

1. On the local stack with the proxy profile: `curl -k https://localhost:8443/calendar/<token>.ics`, then `docker compose logs proxy | tail -1` → the token is in the line.
2. Same for `GET /api/v1/admin/users/<id>/roles` as an admin.

## Expected

No URL credential and no raw user id in any access log, on either path form.

## Analysis

Extend the map: `~^(?<p>/(?:api/v1/)?(?:calendar|avatars|storage))/` → `$p/:token`, and `~^(?<p>/api/v1/admin/users)/[^/]+(?<rest>/.*)?$` → `$p/:id$rest`. Add both to the SF-001 log grep test. Consider moving `LEGACY_API_PATHS` to `redirect` for the calendar route early (a 308 still logs the token once per poll, so the mask is needed either way). The SPA nginx log is not affected (it serves no API paths).

## Acceptance criteria

- [x] The log grep test covers the legacy calendar path and the admin user paths and passes
- [x] `retention.md` statement about logs holds for both path forms
