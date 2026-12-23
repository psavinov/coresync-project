# API error codes (I-01.10)

Every 4xx/5xx JSON response looks like:

```json
{"code": "EMAIL_TAKEN", "message": "User with this email already exists, please login instead.", "error": "Bad Request"}
```

- `code` is stable: the web app shows `errors.<code>` from `frontend/coresync/src/locales/<lang>/errors.json` (I-01.11) and falls back to `message`.
- `message` stays English, for logs and API clients. Don't parse it.
- Extra fields: `fields` on `VALIDATION_ERROR`, `params` on `NOT_FOUND` (`{"entity": "goal"}`).
- Without a specific code the status decides (`backend/src/util/http.py` `STATUS_CODES`).
- Analytics ingestion (`POST /api/v1/events`) keeps its own dotted codes (`event.*`, `batch.*`).

## By status

| Status | Default code |
|--------|--------------|
| 400 | `BAD_REQUEST` |
| 401 | `UNAUTHORIZED` |
| 403 | `FORBIDDEN` |
| 404 | `NOT_FOUND` |
| 405 | `METHOD_NOT_ALLOWED` |
| 409 | `CONFLICT` |
| 413 | `PAYLOAD_TOO_LARGE` |
| 415 | `UNSUPPORTED_MEDIA_TYPE` |
| 429 | `RATE_LIMITED` |
| 500 | `SERVER_ERROR` |
| 503 | `SERVICE_UNAVAILABLE` |

## Specific codes

| Area | Codes |
|------|-------|
| Sign-up / log-in | `EMAIL_TAKEN`, `CAPTCHA_FAILED`, `TERMS_REQUIRED`, `INVALID_CREDENTIALS`, `USER_NOT_FOUND`, `NO_PASSWORD`, `INVALID_LINK`, `DOB_REQUIRED`, `AGE_RESTRICTED` (`params.min_age`) |
| Google / Facebook | `GOOGLE_CREDENTIAL_REQUIRED`, `INVALID_GOOGLE_CREDENTIAL`, `GOOGLE_EMAIL_UNVERIFIED`, `GOOGLE_ACCOUNT_MISMATCH` (SF-046), `FACEBOOK_TOKEN_REQUIRED`, `INVALID_FACEBOOK_TOKEN`, `FACEBOOK_UNAVAILABLE`, `FACEBOOK_NO_EMAIL` |
| Passwords | `PASSWORD_REQUIRED`, `PASSWORD_TOO_SHORT`, `PASSWORD_TOO_LONG`, `PASSWORD_BREACHED`, `PASSWORD_TOO_WEAK`, `PASSWORD_REJECTED`, `PASSWORD_UNCHANGED`, `WRONG_PASSWORD` |
| Values, goals, actions | `DUPLICATE_TITLE`, `UNKNOWN_TEMPLATE`, `VALUE_HAS_GOALS`, `GOAL_HAS_SUB_GOALS`, `PARENT_VALUE_MISMATCH`, `VALUE_MISMATCH`, `RESTORE_PARENT_FIRST` |
| Check-ins | `INVALID_DATE`, `FUTURE_OCCURRENCE`, `NOT_AN_OCCURRENCE` |
| Consents | `CONSENT_REQUIRED` |
| Sensitive / admin actions | `REAUTH_REQUIRED` (401, `max_age_minutes`): the login is older than the endpoint allows; refreshing doesn't help, log in again (I-07.08) |
| Re-authentication / two-step | `REAUTH_FAILED`, `MFA_REQUIRED`, `MFA_INVALID`, `MFA_EXPIRED` (the 5-minute login step ran out), `MFA_SETUP_EXPIRED`, `MFA_ALREADY_ENABLED`, `MFA_NOT_ENABLED` (I-13.04/06). Login with MFA on answers 200 `{mfa_required, mfa_token}`; finish with `POST /auth/mfa` |
| Plan entitlements (I-07.06) | `FEATURE_NOT_AVAILABLE` (403, `feature`): the user's roles don't include it; `LIMIT_REACHED` (403, `feature`, `limit`, `resets_at`: ISO end of the day/week/month for rate limits, `null` for totals such as `values.max`). Both carry `upgrade` (I-07.13): `{plan, plan_name}` (+ `limit` for limits, `null` = unlimited) of the smallest plan that would help, or `null`. The English `message` of `FEATURE_NOT_AVAILABLE` names both, e.g. "Webhooks: available on Premium." (B-079; labels in `rbac/features.LABELS`). The SPA turns them into `errors:plan.*` messages (`util/api/errorMessages.planMessage`) |
| Admin API (I-07.09/10, staff only, not translated) | `ROLE_EXISTS`, `ROLE_BUILT_IN`, `ROLE_IS_DEFAULT`, `ROLE_IN_USE`, `UNKNOWN_ROLE`, `NOT_ALLOWED`, `EMAIL_NOT_VERIFIED`, `OWN_ADMIN_ROLE`, `LAST_ADMIN` (400/409) |
| Profile | `HANDLE_TAKEN` (409), `HANDLE_CHANGE_TOO_SOON` (429, `retry_after` ISO time), `SOCIAL_AGE_RESTRICTED` (403) |
| Account deletion | `WRONG_PASSWORD`, `CONFIRMATION_MISMATCH` (Google-only accounts confirm with their email) |
| Passkeys (`/auth/passkey*`, `/users/<id>/passkeys*`) | `PASSKEY_INVALID` (400 registration / 401 sign-in: verification failed, unknown credential), `PASSKEY_EXPIRED` (challenge used, expired or from another ceremony), `PASSKEY_EXISTS`, `PASSKEY_LIMIT` (10 per account), `REAUTH_REQUIRED` (add/remove) |
| Feedback widget (`POST /api/v1/support/tickets`) | `VALIDATION_ERROR` (`type`, `body`, `subject`, `context`, `screenshot`), `PAYLOAD_TOO_LARGE` (413: body over ~2.8 MB), `RATE_LIMITED` (10 per hour) |
| Data export (`GET /users/<id>/export`) | `EXPORT_TOO_LARGE` (413: more than 200,000 documents; handled by support until a background export exists), `RATE_LIMITED` (3 per hour) |
| Idempotency keys (I-15.05, [idempotency.md](idempotency.md)) | `IDEMPOTENCY_KEY_INVALID` (400), `IDEMPOTENCY_IN_PROGRESS` (409, `Retry-After`), `IDEMPOTENCY_KEY_REUSED` (422). API-client errors, not translated |
| Concurrency (I-15.06, [concurrency.md](concurrency.md)) | `PRECONDITION_FAILED` (412, `ETag` = current version) |
| Native-app tokens (I-15.09, [mobile-auth.md](mobile-auth.md)) | `ORIGIN_NOT_ALLOWED` (403) |
| AI drafts (plans/16, [docs/ai/README.md](../ai/README.md)) | `AI_DISABLED` (503: the `ai_kill_switch` flag or `AI_DISABLED` setting is on, I-16.04); `AI_OPT_IN_REQUIRED` (403: AI suggestions are off in Settings, I-16.05); `AI_UNAVAILABLE` (503: no valid AI answer right now; the feature falls back or the UI says so); `LIMIT_REACHED` with `feature: ai.requests_per_day` (Premium 30, Free 3 a day) |
| Validation | `VALIDATION_ERROR` + `fields: [{field, rule, params}]` |

## Validation `fields`

| Pydantic error | `rule` | `params` |
|----------------|--------|----------|
| missing | `required` | `{}` |
| string too short / long | `min_length` / `max_length` | `{min}` / `{max}` |
| pattern mismatch | `format` | `{}` |
| number bounds | `range` | `{min, max}` (both ends for known fields, e.g. importance 1–5) |
| literal / enum | `one_of` | `{allowed}` |

Example: `{"field": "weight", "rule": "range", "params": {"min": 1, "max": 5}}` → "Importance must be between 1 and 5".
