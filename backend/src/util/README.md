# Shared helpers

Look here before writing a helper. Grouped by topic:

| Topic | Files |
|-------|-------|
| Requests and responses | [`http.py`](http.py), [`json_util.py`](json_util.py), [`pagination.py`](pagination.py), [`concurrency.py`](concurrency.py), [`idempotency.py`](idempotency.py), [`api_version.py`](api_version.py) |
| Protection | [`rate_limit.py`](rate_limit.py), [`bot_protection.py`](bot_protection.py), [`security_headers.py`](security_headers.py), [`csp_reports.py`](csp_reports.py), [`passwords.py`](passwords.py), [`email_domains.py`](email_domains.py), [`age.py`](age.py), [`google_auth.py`](google_auth.py) |
| Encryption | [`field_crypto.py`](field_crypto.py) |
| Uploaded pictures | [`images.py`](images.py) |
| Time | [`time_util.py`](time_util.py), [`date_util.py`](date_util.py), [`user_timezone.py`](user_timezone.py) |
| Planning data | [`actions.py`](actions.py), [`action_logs.py`](action_logs.py), [`archive.py`](archive.py), [`pauses.py`](pauses.py), [`goal_measure.py`](goal_measure.py), [`reminder_schedule.py`](reminder_schedule.py), [`reminder_skips.py`](reminder_skips.py), [`insight_dismissals.py`](insight_dismissals.py), [`change_log.py`](change_log.py) |
| Users | [`users.py`](users.py), [`profiles.py`](profiles.py), [`derived_signals.py`](derived_signals.py), [`ui_hints.py`](ui_hints.py) |
| Privacy | [`account_deletion.py`](account_deletion.py), [`deletion_ledger.py`](deletion_ledger.py), [`data_export.py`](data_export.py), [`retention.py`](retention.py), [`retired_fields.py`](retired_fields.py) |
| Logs, metrics, errors | [`logging_setup.py`](logging_setup.py), [`metrics.py`](metrics.py), [`error_tracking.py`](error_tracking.py), [`sourcemaps.py`](sourcemaps.py) |
| Redis and delivery | [`redis_client.py`](redis_client.py), [`pubsub.py`](pubsub.py), [`deliveries.py`](deliveries.py), [`ulid.py`](ulid.py) |
| Data checks | [`consistency.py`](consistency.py) |

If a helper serves one feature only, keep it in that feature's package.
