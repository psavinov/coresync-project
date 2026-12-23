# Route inventory (SR-01)

Generated from the Flask `url_map` of `create_app()` (API service) plus `events_app` routes; decorators read from each view's source. Every route also answers under `/api/v1` (I-15.01 alias), except those listed with the prefix, which exist only there. `HEAD`/`OPTIONS` omitted. Rate limits are per client IP unless noted.

| Method | Path | Module | Access | Rate limit / extras |
|---|---|---|---|---|
| GET | `/api/v1/admin/audit` | rbac.admin_controller | Staff: admin.access + MFA + 15-min login + audit |  |
| GET | `/api/v1/admin/csp-reports` | controller.csp_report_controller | Staff: admin.access + MFA + 15-min login + audit |  |
| GET | `/api/v1/admin/errors` | controller.error_controller | Staff: admin.access + MFA + 15-min login + audit |  |
| GET | `/api/v1/admin/errors/<fingerprint>` | controller.error_controller | Staff: admin.access + MFA + 15-min login + audit |  |
| GET | `/api/v1/admin/experiments` | experiments.controller | Staff: admin.access + MFA + 15-min login + audit |  |
| POST | `/api/v1/admin/experiments` | experiments.controller | Staff: admin.access + MFA + 15-min login + audit |  |
| DELETE | `/api/v1/admin/experiments/<key>` | experiments.controller | Staff: admin.access + MFA + 15-min login + audit |  |
| GET | `/api/v1/admin/experiments/<key>` | experiments.controller | Staff: admin.access + MFA + 15-min login + audit |  |
| PATCH | `/api/v1/admin/experiments/<key>` | experiments.controller | Staff: admin.access + MFA + 15-min login + audit |  |
| GET | `/api/v1/admin/experiments/<key>/results` | experiments.controller | Staff: admin.access + MFA + 15-min login + audit |  |
| POST | `/api/v1/admin/experiments/<key>/start` | experiments.controller | Staff: admin.access + MFA + 15-min login + audit |  |
| POST | `/api/v1/admin/experiments/<key>/stop` | experiments.controller | Staff: admin.access + MFA + 15-min login + audit |  |
| GET | `/api/v1/admin/features` | rbac.admin_controller | Staff: admin.access + MFA + 15-min login + audit |  |
| GET | `/api/v1/admin/flags` | flags.admin_controller | Staff: admin.access + MFA + 15-min login + audit |  |
| POST | `/api/v1/admin/flags` | flags.admin_controller | Staff: admin.access + MFA + 15-min login + audit |  |
| DELETE | `/api/v1/admin/flags/<key>` | flags.admin_controller | Staff: admin.access + MFA + 15-min login + audit |  |
| GET | `/api/v1/admin/flags/<key>` | flags.admin_controller | Staff: admin.access + MFA + 15-min login + audit |  |
| PATCH | `/api/v1/admin/flags/<key>` | flags.admin_controller | Staff: admin.access + MFA + 15-min login + audit |  |
| PUT | `/api/v1/admin/flags/<key>` | flags.admin_controller | Staff: admin.access + MFA + 15-min login + audit |  |
| GET | `/api/v1/admin/flags/<key>/evaluate` | flags.admin_controller | Staff: admin.access + MFA + 15-min login + audit |  |
| GET | `/api/v1/admin/jobs/failed` | controller.jobs_admin_controller | Staff: admin.access + MFA + 15-min login + audit |  |
| POST | `/api/v1/admin/jobs/failed/<failed_id>/discard` | controller.jobs_admin_controller | Staff: admin.access + MFA + 15-min login + audit |  |
| POST | `/api/v1/admin/jobs/failed/<failed_id>/retry` | controller.jobs_admin_controller | Staff: admin.access + MFA + 15-min login + audit |  |
| GET | `/api/v1/admin/jobs/queues` | controller.jobs_admin_controller | Staff: admin.access + MFA + 15-min login + audit |  |
| GET | `/api/v1/admin/metrics` | analytics.admin_controller | Staff: admin.access + MFA + 15-min login + audit |  |
| GET | `/api/v1/admin/metrics.csv` | analytics.admin_controller | Staff: admin.access + MFA + 15-min login + audit |  |
| GET | `/api/v1/admin/roles` | rbac.admin_controller | Staff: admin.access + MFA + 15-min login + audit |  |
| POST | `/api/v1/admin/roles` | rbac.admin_controller | Staff: admin.access + MFA + 15-min login + audit |  |
| DELETE | `/api/v1/admin/roles/<role_id>` | rbac.admin_controller | Staff: admin.access + MFA + 15-min login + audit |  |
| GET | `/api/v1/admin/roles/<role_id>` | rbac.admin_controller | Staff: admin.access + MFA + 15-min login + audit |  |
| PUT | `/api/v1/admin/roles/<role_id>` | rbac.admin_controller | Staff: admin.access + MFA + 15-min login + audit |  |
| PATCH | `/api/v1/admin/roles/<role_id>/features` | rbac.admin_controller | Staff: admin.access + MFA + 15-min login + audit |  |
| GET | `/api/v1/admin/settings` | rbac.admin_controller | Staff: admin.access + MFA + 15-min login + audit |  |
| PUT | `/api/v1/admin/settings` | rbac.admin_controller | Staff: admin.access + MFA + 15-min login + audit |  |
| GET | `/api/v1/admin/social/reports` | social.moderation_controller | Staff: moderation.access + MFA + 15-min login + audit |  |
| GET | `/api/v1/admin/social/reports/<report_id>` | social.moderation_controller | Staff: moderation.access + MFA + 15-min login + audit |  |
| PATCH | `/api/v1/admin/social/reports/<report_id>` | social.moderation_controller | Staff: moderation.access + MFA + 15-min login + audit |  |
| GET | `/api/v1/admin/suggestions/<kind>` | suggestions.admin_controller | Staff: admin.access + MFA + 15-min login + audit |  |
| POST | `/api/v1/admin/suggestions/<kind>` | suggestions.admin_controller | Staff: admin.access + MFA + 15-min login + audit |  |
| DELETE | `/api/v1/admin/suggestions/<kind>/<template_id>` | suggestions.admin_controller | Staff: admin.access + MFA + 15-min login + audit |  |
| GET | `/api/v1/admin/suggestions/<kind>/<template_id>` | suggestions.admin_controller | Staff: admin.access + MFA + 15-min login + audit |  |
| PUT | `/api/v1/admin/suggestions/<kind>/<template_id>` | suggestions.admin_controller | Staff: admin.access + MFA + 15-min login + audit |  |
| POST | `/api/v1/admin/suggestions/import` | suggestions.admin_controller | Staff: admin.access + MFA + 15-min login + audit |  |
| GET | `/api/v1/admin/tickets` | support.admin_controller | Staff: admin.access + MFA + 15-min login + audit |  |
| GET | `/api/v1/admin/tickets/<ticket_id>` | support.admin_controller | Staff: admin.access + MFA + 15-min login + audit |  |
| PATCH | `/api/v1/admin/tickets/<ticket_id>` | support.admin_controller | Staff: admin.access + MFA + 15-min login + audit |  |
| GET | `/api/v1/admin/tickets/<ticket_id>/attachments/<attachment_id>` | support.admin_controller | Staff: admin.access + MFA + 15-min login + audit |  |
| POST | `/api/v1/admin/tickets/<ticket_id>/replies` | support.admin_controller | Staff: admin.access + MFA + 15-min login + audit |  |
| PUT | `/api/v1/admin/users/<user_id>/cohorts` | flags.admin_controller | Staff: admin.access + MFA + 15-min login + audit |  |
| GET | `/api/v1/admin/users/<user_id>/entitlements` | rbac.admin_controller | Staff: admin.access + MFA + 15-min login + audit |  |
| GET | `/api/v1/admin/users/<user_id>/roles` | rbac.admin_controller | Staff: admin.access + MFA + 15-min login + audit |  |
| POST | `/api/v1/admin/users/<user_id>/roles` | rbac.admin_controller | Staff: admin.access + MFA + 15-min login + audit |  |
| DELETE | `/api/v1/admin/users/<user_id>/roles/<role>` | rbac.admin_controller | Staff: admin.access + MFA + 15-min login + audit |  |
| POST | `/api/v1/admin/users/<user_id>/suspend` | social.moderation_controller | Staff: moderation.access + MFA + 15-min login + audit |  |
| GET | `/api/v1/avatars/<token>` | storage.avatars | Public, URL token is the credential | rate 600, 60, avatar_get |
| POST | `/api/v1/client-errors` | controller.error_controller | Public | rate 30, 60, client_errors |
| POST | `/api/v1/csp-reports` | controller.csp_report_controller | Public | rate 60, 60, csp_reports |
| POST | `/api/v1/events` | controller.analytics_controller | Public | rate 60, 60, client_events |
| POST | `/api/v1/me/experiments/<key>/exposure` | experiments.controller | User | rate 120, 60, experiment_exposure |
| GET | `/api/v1/storage/<token>` | storage.controller | Public, URL token is the credential | rate 120, 60, storage_get |
| PUT | `/api/v1/storage/<token>` | storage.controller | Public, URL token is the credential | rate 30, 60, storage_put |
| POST | `/api/v1/support/tickets` | support.controller | User | rate 10, 3600, support_ticket; idempotent |
| GET | `/app-config` | app_config.controller | Public | rate 120, 60, app_config |
| GET | `/auth/challenge` | auth.auth_controller | Public | rate 30, 60, challenge |
| POST | `/auth/email-change/cancel` | auth.email_change | Public | rate 10, 60, email_change_cancel |
| POST | `/auth/email-change/confirm` | auth.email_change | Public | rate 10, 60, email_change_confirm |
| POST | `/auth/fb` | auth.auth_controller | Public | rate 10, 60, facebook |
| POST | `/auth/forgot` | auth.password_reset | Public | rate 5, 600, forgot_password |
| POST | `/auth/google` | auth.auth_controller | Public | rate 10, 60, google |
| POST | `/auth/login` | auth.auth_controller | Public | rate 10, 60, login |
| POST | `/auth/logout` | auth.auth_controller | Refresh cookie + X-CoreSync-Client/Origin |  |
| POST | `/auth/logout-all` | auth.auth_controller | User (bearer) + cookie CSRF check |  |
| POST | `/auth/mfa` | auth.mfa | Public | rate 10, 60, mfa_login |
| POST | `/auth/passkey` | auth.passkeys | Public | rate 10, 60, passkey_login |
| POST | `/auth/passkey/options` | auth.passkeys | Public | rate 20, 60, passkey_login_options |
| POST | `/auth/reauth` | auth.reauth | User | rate 10, 60, reauth |
| POST | `/auth/refresh` | auth.auth_controller | Refresh cookie + X-CoreSync-Client/Origin | rate 30, 60, refresh |
| POST | `/auth/reset` | auth.password_reset | Public | rate 10, 600, reset_password |
| POST | `/auth/token` | auth.token_endpoint | Public | rate 30, 60, auth_token |
| POST | `/auth/token/revoke` | auth.token_endpoint | Public | rate 30, 60, auth_token_revoke |
| POST | `/auth/verify-email` | auth.verification | Public | rate 10, 60, verify_email |
| POST | `/auth/verify-email/resend` | auth.verification | User | rate 3, 600, verify_email_resend |
| GET | `/calendar/<token>.ics` | calendar_feed.controller | Public, URL token is the credential |  |
| GET | `/docs` | api_docs.controller | Public |  |
| GET | `/email/unsubscribe` | controller.unsubscribe_controller | Public, URL token is the credential |  |
| POST | `/email/unsubscribe` | controller.unsubscribe_controller | Public, URL token is the credential |  |
| GET | `/events/health` | events.blueprint | Public |  |
| GET | `/events/stream` | events.blueprint | User (bearer) |  |
| GET | `/health/live` | controller.health_controller | Public |  |
| GET | `/health/ready` | controller.health_controller | Public |  |
| GET | `/import/templates/<name>` | data_import.controller | Public |  |
| GET | `/me/entitlements` | rbac.me_controller | User |  |
| GET | `/openapi.json` | api_docs.controller | Public |  |
| GET | `/ping` | app_factory | Public |  |
| GET | `/places` | places.controller | User | rate 60, 60, places |
| GET | `/places/<place_id>` | places.controller | User | rate 120, 60, place |
| GET | `/social/badge` | social.chat | User |  |
| GET | `/social/blocks` | social.controller | User |  |
| POST | `/social/blocks` | social.controller | User | rate 60, 3600, social_block |
| DELETE | `/social/blocks/<block_id>` | social.controller | User |  |
| GET | `/social/contacts` | social.contacts | User |  |
| DELETE | `/social/contacts/<contact_id>` | social.contacts | User | rate 60, 3600, social_contact_remove |
| GET | `/social/conversations` | social.chat | User |  |
| GET | `/social/conversations/<conversation_id>/messages` | social.chat | User |  |
| POST | `/social/conversations/<conversation_id>/messages` | social.chat | User | rate 20, 60, social_message |
| POST | `/social/conversations/<conversation_id>/read` | social.chat | User |  |
| GET | `/social/invites` | social.invites | User | feature social.enabled |
| POST | `/social/invites` | social.invites | User | rate 30, 3600, social_invite; feature social.enabled; idempotent |
| POST | `/social/invites/<invite_id>/accept` | social.invites | User | rate 60, 3600, social_invite_respond; feature social.enabled |
| POST | `/social/invites/<invite_id>/decline` | social.invites | User | rate 60, 3600, social_invite_respond; feature social.enabled |
| POST | `/social/invites/<invite_id>/withdraw` | social.invites | User | rate 60, 3600, social_invite_respond; feature social.enabled |
| GET | `/social/matches` | social.discover | User | feature social.enabled |
| POST | `/social/matches/<card_id>/dismiss` | social.discover | User | feature social.enabled |
| POST | `/social/reports` | social.controller | User | rate 20, 3600, social_report; idempotent |
| GET | `/static/<path:filename>` | flask.app | Public |  |
| GET | `/suggestions/values` | suggestions.controller | Public |  |
| GET | `/suggestions/values/<key>` | suggestions.controller | Public |  |
| POST | `/users` | controller.user_controller | Public | rate 5, 60, signup |
| DELETE | `/users/<user_id>` | controller.user_controller | User (own id) + recent login or password in body | rate 5, 600, delete_account |
| PATCH | `/users/<user_id>` | controller.user_controller | User (own id) |  |
| GET | `/users/<user_id>/action-logs` | controller.action_log_controller | User (own id) |  |
| GET | `/users/<user_id>/actions` | controller.action_controller | User (own id) |  |
| POST | `/users/<user_id>/actions` | controller.action_controller | User (own id) | idempotent |
| DELETE | `/users/<user_id>/actions/<action_id>` | controller.action_controller | User (own id) |  |
| PATCH | `/users/<user_id>/actions/<action_id>` | controller.action_controller | User (own id) |  |
| POST | `/users/<user_id>/actions/<action_id>/archive` | controller.action_controller | User (own id) |  |
| POST | `/users/<user_id>/actions/<action_id>/logs` | controller.action_log_controller | User (own id) | rate 120, 60, check_ins; idempotent |
| DELETE | `/users/<user_id>/actions/<action_id>/logs/<date>` | controller.action_log_controller | User (own id) |  |
| PATCH | `/users/<user_id>/actions/<action_id>/notifications` | controller.action_controller | User (own id) |  |
| POST | `/users/<user_id>/actions/<action_id>/restore` | controller.action_controller | User (own id) |  |
| POST | `/users/<user_id>/actions/batch` | controller.action_controller | User (own id) | idempotent |
| GET | `/users/<user_id>/actions/due-today` | controller.notification_controller | User (own id) |  |
| POST | `/users/<user_id>/ai/goal-sharpening` | ai.controller | User (own id) | rate 30, 60, ai |
| POST | `/users/<user_id>/ai/report-explanation` | ai.controller | User (own id) | rate 30, 60, ai |
| GET | `/users/<user_id>/ai/weekly-summary` | ai.controller | User (own id) |  |
| DELETE | `/users/<user_id>/avatar` | storage.avatars | User (own id) | rate 30, 3600, avatar_delete |
| POST | `/users/<user_id>/avatar/confirm` | storage.avatars | User (own id) | rate 20, 3600, avatar_confirm |
| POST | `/users/<user_id>/avatar/upload-url` | storage.avatars | User (own id) | rate 20, 3600, avatar_upload |
| DELETE | `/users/<user_id>/calendar-feed` | calendar_feed.controller | User (own id) |  |
| GET | `/users/<user_id>/calendar-feed` | calendar_feed.controller | User (own id) |  |
| POST | `/users/<user_id>/calendar-feed` | calendar_feed.controller | User (own id) |  |
| GET | `/users/<user_id>/consents` | auth.consents | User (own id) |  |
| POST | `/users/<user_id>/consents` | auth.consents | User (own id) | rate 30, 60, consents |
| GET | `/users/<user_id>/devices` | devices.controller | User (own id) |  |
| POST | `/users/<user_id>/devices` | devices.controller | User (own id) | rate 30, 3600, device_register |
| DELETE | `/users/<user_id>/devices/<device_id>` | devices.controller | User (own id) |  |
| GET | `/users/<user_id>/export` | controller.user_controller | User (own id) | rate 3, 3600, data_export |
| GET | `/users/<user_id>/follow-through` | controller.action_log_controller | User (own id) |  |
| GET | `/users/<user_id>/goals` | controller.goal_controller | User (own id) |  |
| POST | `/users/<user_id>/goals` | controller.goal_controller | User (own id) | idempotent |
| DELETE | `/users/<user_id>/goals/<goal_id>` | controller.goal_controller | User (own id) |  |
| PATCH | `/users/<user_id>/goals/<goal_id>` | controller.goal_controller | User (own id) |  |
| POST | `/users/<user_id>/goals/<goal_id>/archive` | controller.goal_controller | User (own id) |  |
| POST | `/users/<user_id>/goals/<goal_id>/restore` | controller.goal_controller | User (own id) |  |
| POST | `/users/<user_id>/import` | data_import.controller | User (own id) | rate 20, 3600, import_commit; idempotent |
| POST | `/users/<user_id>/import/preview` | data_import.controller | User (own id) | rate 60, 3600, import_preview |
| GET | `/users/<user_id>/inbox` | notifications.controller | User (own id) |  |
| POST | `/users/<user_id>/inbox/<notification_id>/read` | notifications.controller | User (own id) |  |
| POST | `/users/<user_id>/inbox/read-all` | notifications.controller | User (own id) |  |
| GET | `/users/<user_id>/inbox/unread-count` | notifications.controller | User (own id) |  |
| DELETE | `/users/<user_id>/insights/<code>/<entity_id>/dismiss` | controller.report_controller | User (own id) |  |
| PUT | `/users/<user_id>/insights/<code>/<entity_id>/dismiss` | controller.report_controller | User (own id) |  |
| DELETE | `/users/<user_id>/mfa` | auth.mfa | User (own id) + recent login | rate 5, 600, mfa_disable |
| GET | `/users/<user_id>/mfa` | auth.mfa | User (own id) |  |
| POST | `/users/<user_id>/mfa/enable` | auth.mfa | User (own id) + recent login | rate 10, 600, mfa_enable |
| POST | `/users/<user_id>/mfa/recovery-codes` | auth.mfa | User (own id) + recent login | rate 5, 600, mfa_recovery_codes |
| POST | `/users/<user_id>/mfa/setup` | auth.mfa | User (own id) + recent login | rate 10, 600, mfa_setup |
| GET | `/users/<user_id>/missed-occurrences` | controller.action_log_controller | User (own id) |  |
| GET | `/users/<user_id>/notification-preferences` | notifications.controller | User (own id) |  |
| PATCH | `/users/<user_id>/notification-preferences` | notifications.controller | User (own id) |  |
| GET | `/users/<user_id>/notifications` | controller.notification_controller | User (own id) |  |
| PUT | `/users/<user_id>/onboarding` | controller.user_controller | User (own id) |  |
| GET | `/users/<user_id>/passkeys` | auth.passkeys | User (own id) |  |
| POST | `/users/<user_id>/passkeys` | auth.passkeys | User (own id) + recent login | rate 10, 600, passkey_register |
| DELETE | `/users/<user_id>/passkeys/<passkey_id>` | auth.passkeys | User (own id) + recent login | rate 10, 600, passkey_delete |
| PATCH | `/users/<user_id>/passkeys/<passkey_id>` | auth.passkeys | User (own id) | rate 30, 600, passkey_rename |
| POST | `/users/<user_id>/passkeys/options` | auth.passkeys | User (own id) + recent login | rate 10, 600, passkey_options |
| POST | `/users/<user_id>/password` | auth.account | User (own id) + recent login or password in body | rate 5, 600, change_password |
| DELETE | `/users/<user_id>/pending-email` | auth.email_change | User (own id) |  |
| GET | `/users/<user_id>/profile` | controller.profile_controller | User (own id) |  |
| PATCH | `/users/<user_id>/profile` | controller.profile_controller | User (own id) | rate 30, 60, profile_update |
| POST | `/users/<user_id>/profile/preview` | controller.profile_controller | User (own id) | rate 120, 60, profile_preview |
| GET | `/users/<user_id>/report` | controller.report_controller | User (own id) | feature reports.enabled |
| GET | `/users/<user_id>/reports` | controller.report_controller | User (own id) |  |
| POST | `/users/<user_id>/reports` | controller.report_controller | User (own id) | rate SNAPSHOTS_PER_DAY, DAY_SECONDS, report_snapshot; feature reports.enabled; idempotent |
| GET | `/users/<user_id>/reports/<report_id>` | controller.report_controller | User (own id) |  |
| GET | `/users/<user_id>/reports/compare` | controller.report_controller | User (own id) | feature reports.compare |
| GET | `/users/<user_id>/reports/why` | controller.report_controller | User (own id) |  |
| GET | `/users/<user_id>/sessions` | auth.account | User (own id) |  |
| DELETE | `/users/<user_id>/sessions/<session_id>` | auth.account | User (own id) |  |
| GET | `/users/<user_id>/social/eligibility` | controller.profile_controller | User (own id) | rate 60, 60, social_eligibility |
| GET | `/users/<user_id>/suggestions/actions` | suggestions.controller | User (own id) | feature suggestions.actions; quota |
| POST | `/users/<user_id>/suggestions/events` | suggestions.controller | User (own id) | rate 60, 60, suggestion_events |
| GET | `/users/<user_id>/suggestions/goals` | suggestions.controller | User (own id) | feature suggestions.goals; quota |
| GET | `/users/<user_id>/survey` | controller.survey_controller | User (own id) |  |
| POST | `/users/<user_id>/survey` | controller.survey_controller | User (own id) | rate 20, 60, survey |
| GET | `/users/<user_id>/values` | controller.value_controller | User (own id) |  |
| POST | `/users/<user_id>/values` | controller.value_controller | User (own id) | idempotent |
| DELETE | `/users/<user_id>/values/<value_id>` | controller.value_controller | User (own id) |  |
| PATCH | `/users/<user_id>/values/<value_id>` | controller.value_controller | User (own id) |  |
| POST | `/users/<user_id>/values/<value_id>/archive` | controller.value_controller | User (own id) |  |
| POST | `/users/<user_id>/values/<value_id>/restore` | controller.value_controller | User (own id) |  |
| PUT | `/users/<user_id>/values/order` | controller.value_controller | User (own id) |  |
| GET | `/users/<user_id>/webhooks` | webhooks.controller | User (own id) |  |
| POST | `/users/<user_id>/webhooks` | webhooks.controller | User (own id) | rate 20, 3600, webhook_write; feature service.FEATURE |
| DELETE | `/users/<user_id>/webhooks/<webhook_id>` | webhooks.controller | User (own id) |  |
| PATCH | `/users/<user_id>/webhooks/<webhook_id>` | webhooks.controller | User (own id) | rate 20, 3600, webhook_write |
| GET | `/users/<user_id>/webhooks/<webhook_id>/deliveries` | webhooks.controller | User (own id) |  |
| POST | `/users/<user_id>/webhooks/<webhook_id>/deliveries/<delivery_id>/redeliver` | webhooks.controller | User (own id) | rate 30, 3600, webhook_redeliver; feature service.FEATURE |
| POST | `/users/<user_id>/webhooks/<webhook_id>/secret` | webhooks.controller | User (own id) | rate 20, 3600, webhook_write; feature service.FEATURE |
| POST | `/users/<user_id>/webhooks/<webhook_id>/test` | webhooks.controller | User (own id) | rate 10, 3600, webhook_test; feature service.FEATURE |

**Totals:** 211 method+path pairs. User: 120, Staff: 54, Public: 35, Refresh cookie + X-CoreSync-Client/Origin: 2

## Not HTTP but entry points

| Entry point | Trust | Notes |
|---|---|---|
| Dramatiq worker + scheduler (`backend/src/jobs`, 23 modules) | internal (Redis queue) | retention, digests, matching, purge, webhooks delivery, support mailbox, bounce mailbox |
| Support mailbox IMAP poll (`jobs/support_mailbox.py`, `support/inbound.py`) | **untrusted** inbound email | creates/updates `support_tickets` |
| Bounce/complaint IMAP poll (`email_delivery/bounces.py`, `complaints.py`) | **untrusted** inbound email | VERP HMAC required (B-020) |
| Outgoing webhooks (`webhooks/service.py`) | user-supplied URLs | SSRF surface → SR-07 |
| CLI scripts (`backend/src/scripts`, 9) and migrations (57) | operator | role grants (admin by user id), imports |
| SSE `/events/stream` (events service, gevent) | bearer token in header | per-user/IP stream caps (I-08.10) |
| `/metrics` (proxy) | `METRICS_TOKEN` required outside dev | Prometheus |
| `/static/<path>`, `/docs`, `/openapi.json` | public | API docs on only when `api_docs` (default: dev mode) |

## Observations

- Every `/users/<user_id>/…` route uses `token_required` or `requires_recent_auth`, both of which 403 a path id ≠ token `sub`.
- Every `/api/v1/admin/…` route uses `admin_required` (IP allowlist → token → feature → MFA claim → 15-min login → per-staff limit → audit).
- Public state-changing routes: sign-up, login family, forgot/reset, verify-email, email-change confirm/cancel (token in body), passkey login, `/auth/token*`, unsubscribe (token in URL), client-errors, csp-reports, analytics events, avatar/storage tokens. All rate-limited except unsubscribe.
- `/auth/fb` is live code but not used by the SPA (only in the generated schema); answers 503 unless Facebook credentials are configured → SF-004.
- No billing/Stripe routes exist yet (plan 10 not built): SR-13 has nothing to review beyond the design.
