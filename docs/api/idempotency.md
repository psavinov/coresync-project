# Idempotency keys for creates (I-15.05)

Send `Idempotency-Key: <unique string>` (1–255 visible ASCII characters, e.g. a UUID) with a create. Resend the
**same key** when you retry the same request: the API returns the original response, with
`Idempotent-Replayed: true`, instead of creating a duplicate. Records are kept for 24 hours.

| Situation | Answer |
|-----------|--------|
| First request | runs normally; its response is stored (2xx and 4xx except 429) |
| Retry, same key + same request | the stored response, `Idempotent-Replayed: true` |
| Same key, different method/path/body | 422 `IDEMPOTENCY_KEY_REUSED` |
| Retry while the first is still running | 409 `IDEMPOTENCY_IN_PROGRESS`, `Retry-After: 1` |
| Key malformed | 400 `IDEMPOTENCY_KEY_INVALID` |
| First request ended in 5xx, 429 or a redirect | nothing stored: the retry runs again |

Keys are scoped to the signed-in user; requests without a valid token ignore the header. The old unversioned paths
and `/api/v1` share keys (the path is compared without the prefix).

## Endpoints

Only creates marked `@idempotent` (`backend/src/util/idempotency.py`) honour the header; elsewhere it is ignored, so
responses with secrets (MFA recovery codes, tokens) are never stored. Currently: `POST` values, goals, actions,
actions/batch, action check-ins (`…/logs`), report snapshots, social invites, social reports, support tickets. The
OpenAPI spec lists the header on exactly these. Chat messages are left out so their text stays encrypted at rest
(I-13.19).

## Web app

`request(…, { idempotent: true })` (`src/util/api/client.js`) sends a fresh key and, after a network failure,
retries once with the same key. Pass `idempotencyKey` to reuse a stored key (the offline check-in queue, I-15.12).
Don't set it on other calls: replaying a refresh would trip refresh-token reuse detection.

Storage: `idempotency_keys` (TTL index on `expires_at`, `_id` = hash of user + key, raw key not stored), erased with
the account and included in the data export.
