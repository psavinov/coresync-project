# Rotating `SECRET_KEY` (I-13.18)

`SECRET_KEY` signs (and, through HKDF, keys the opaque social user references, I-06.02, and the per-pair alias salt, I-06.07) access tokens (JWT, `kid` header), one-click unsubscribe links and VERP bounce addresses, and
keys a few one-way hashes (IP and user hashes in logs/consents, the ALTCHA HMAC). Refresh sessions don't depend on
it. With `SECRET_KEY_PREVIOUS` the old key is still **accepted** while only the new one **signs**, so nobody is
logged out and links in sent emails keep working.

## Procedure

1. Generate a new key: `python -c "import secrets; print(secrets.token_urlsafe(48))"` (≥ 32 characters).
2. Deploy with `SECRET_KEY=<new>` and `SECRET_KEY_PREVIOUS=<old>` (API, worker and scheduler: all at once).
   - New access tokens carry the new `kid`; tokens signed with the old key validate until they expire
     (`ACCESS_TOKEN_MINUTES`, 15 by default). Clients refresh silently with their session cookie.
   - Unsubscribe links and bounce addresses signed with the old key are still recognised.
3. Wait at least the access-token lifetime. To keep old **unsubscribe links** working (they never expire), keep
   `SECRET_KEY_PREVIOUS` for as long as emails signed with it may still be clicked — 30 days is a good default for
   digests — then remove it in the next deploy.
4. After removing `SECRET_KEY_PREVIOUS`, any token or link signed with the old key is rejected (401 / "link not valid").

## Two-step verification secrets (I-13.04)

TOTP secrets are stored Fernet-encrypted with `MFA_ENCRYPTION_KEY`, or with `SECRET_KEY` when that isn't set. Set a
separate `MFA_ENCRYPTION_KEY` in production so a `SECRET_KEY` rotation never affects MFA. Either way, the previous key
(`MFA_ENCRYPTION_KEY_PREVIOUS`, or `SECRET_KEY_PREVIOUS`) still decrypts, and a secret is re-encrypted with the new
key the next time its owner enters a code. Keep the previous key until every MFA user has logged in once, or accept
that users who didn't must turn MFA off through support. **Never drop both keys at once**: users with MFA on could no
longer log in (they'd need a recovery code, which is checked without the key).

## Chat messages (I-13.19)

Chat message bodies and conversation previews are stored envelope-encrypted (`util/field_crypto.py`): each value has
its own AES-256-GCM data key, wrapped by `CHAT_ENCRYPTION_KEY` (or a key derived from `SECRET_KEY` when that isn't
set; set a separate key in production). To rotate:

1. Set the new `CHAT_ENCRYPTION_KEY`; put the old value (or, if none was set, the old `SECRET_KEY`) in
   `CHAT_ENCRYPTION_KEY_PREVIOUS`. Deploy: new messages use the new key, old ones still open.
2. `cd backend/src && python -m scripts.rotate_chat_key`: re-wraps every data key under the new key (the message
   ciphertexts aren't touched, so it is quick). Run it again until it reports zeros.
3. Remove `CHAT_ENCRYPTION_KEY_PREVIOUS` and deploy.

**Never drop the old key before step 2 finished**: messages still wrapped by it could no longer be read. Spam
fingerprints are keyed with the chat key too, so rotating restarts the 24-hour same-text window (harmless).

## Webhook signing secrets (I-15.13, SF-025)

Each endpoint's signing secret (`whsec_…`) is stored envelope-encrypted like chat messages, wrapped by
`WEBHOOK_ENCRYPTION_KEY` (or a key derived from `SECRET_KEY` when that isn't set; set a separate key in production).
Receivers never see the wrapping key, so rotating it changes nothing for them. To rotate:

1. Set the new `WEBHOOK_ENCRYPTION_KEY`; put the old value in `WEBHOOK_ENCRYPTION_KEY_PREVIOUS` (if no dedicated key
   was set before, the old `SECRET_KEY` is read through `SECRET_KEY_PREVIOUS` instead). Deploy API **and** workers
   (deliveries are signed in the worker).
2. `cd backend/src && python -m scripts.rotate_webhook_key`: re-wraps every stored secret; run until it reports
   `re-wrapped 0`.
3. Remove `WEBHOOK_ENCRYPTION_KEY_PREVIOUS` and deploy.

If the **signing secrets** themselves may have leaked (not just the wrapping key), each owner gets a new one with
`POST /users/<id>/webhooks/<id>/secret` (shown once; the old one stops working at once) and updates the receiver.

## Browser notifications key (I-11.15)

`VAPID_PRIVATE_KEY` identifies the server to the browser push services; it encrypts nothing. Create it with
`cd backend/src && python -m scripts.vapid_keys` and give the API and the workers the same value. Unset = the feature is
off everywhere.

A subscription belongs to the key it was made with, so there's no overlap period: after a change the worker drops the old
subscriptions, and each browser subscribes again by itself the next time its user opens the app. Until then that
browser gets no notifications (the inbox and email aren't affected), so don't rotate it without a reason. If it leaked,
rotate at once: with it and a stolen subscription someone could send notifications in our name.

## Emergency rotation (key leaked)

Do steps 1–2 **without** `SECRET_KEY_PREVIOUS`: every access token stops working at once (users refresh through
their session cookie, which is unaffected). Also revoke sessions if the attacker may have used them:
`db.users.updateMany({}, {$inc: {token_version: 1}})` and `db.sessions.deleteMany({})` log everyone out.

## Side effects to know

- Hashes keyed with the secret (log/consent IP hashes, error-event user hashes) change with the key, so older and
  newer records can't be joined. Account deletion erases error-event user hashes for both keys while both are set.
- ALTCHA challenges issued before the deploy fail once; the widget fetches a new one.

## Other secrets (I-12.20)

None of these is shared with users, so rotating them logs nobody out. Rotate on a schedule (yearly) and right away
when someone with access leaves or a value may have leaked. Generate values with
`python -c "import secrets; print(secrets.token_urlsafe(32))"` unless the provider issues them.

| Secret | Used by | How to rotate | Side effects |
|--------|---------|---------------|--------------|
| `SMTP_PASSWORD` (+ `SMTP_USERNAME`) | worker (outgoing email) | create the new credential at the relay → deploy worker with it → revoke the old one | none; pause the `email` queue during the switch if the relay can't hold two credentials ([job-backlog.md](job-backlog.md)) |
| `BOUNCE_IMAP_PASSWORD` | worker (`read_bounce_mailbox`, every 5 min) | change the mailbox password → deploy worker | bounces wait in the mailbox until the next successful read |
| `SUPPORT_IMAP_PASSWORD` | worker (`read_support_mailbox`, every 5 min) | change the mailbox password → deploy worker | support mail waits in the mailbox until the next successful read |
| `STORAGE_SECRET_KEY` | api, worker (s3 storage backend, I-05.11) | create a second access key in the storage service → deploy with it → delete the old key | uploads and presigned URLs fail until the new key is deployed |
| `METRICS_TOKEN` | API/events `/metrics` (required outside dev mode; the local `monitoring` profile runs in dev mode without it), the production Prometheus scrape job (bearer token) | set the new token on Prometheus and the API in the same deploy | a few failed scrapes (gap in graphs) |
| `GRAFANA_ADMIN_PASSWORD` (local) / secret file `grafana_admin_password` (production, OB-19) | Grafana break-glass admin, `monitoring/grafana/bootstrap.py` | the value only seeds a fresh volume, so change both: `openssl rand -base64 24 > secrets/grafana_admin_password` → `docker compose … exec -T grafana grafana cli admin reset-admin-password --password-from-stdin < secrets/grafana_admin_password` → secret store. Rotate after every break-glass use ([grafana.md](../observability/grafana.md)) | bootstrap.py fails until file and database agree |
| `grafana_secret_key` (production secret file, OB-19) | Grafana: signs login cookies and remember-me tokens, encrypts data-source secrets in its database | our data sources store no secrets (Prometheus and Alertmanager have no auth), so nothing needs re-encrypting: `openssl rand -hex 32 > secrets/grafana_secret_key` → recreate the container → secret store. If a data source with a password is ever added, re-enter that password after the change | everyone is signed out |
| `grafana_google_client_secret` (production secret file, OB-19) | Grafana Google sign-in | create a new secret on the OAuth client in Google Cloud → write the file → recreate the container → delete the old secret in Google | none (the client id stays) |
| `BACKUP_PASSPHRASE` | `scripts/backup.sh` / `restore.sh` | new passphrase for **new** backups; keep the old one in the secret store until every backup made with it has expired | old backups need the old passphrase ([backup-restore.md](backup-restore.md)) |
| `MONGO_MONITOR_PASSWORD` (user `MONGO_MONITOR_USERNAME`, role `clusterMonitor`, OB-05) | `mongodb-exporter` (`MONGODB_URI`) | `mongosh -u root` → `db.getSiblingDB("admin").changeUserPassword("<monitor user>", "<new>")` → update the secret store → restart `mongodb-exporter` | the user can't read application data (a `find` on any collection fails with Unauthorized); only the exporter breaks until the restart (`up{job="mongo"} == 0`). An existing volume gets the user with `scripts/mongo_enable_auth.sh` |
| `MONGO_METRICS_PASSWORD` (user `MONGO_METRICS_USERNAME`, role `coresyncMetricsRead`, OB-12) | `metrics-exporter`; production: the secret file `MONGO_METRICS_PASSWORD_SECRET` (default `secrets/mongo_metrics_password`, mounted as `MONGO_METRICS_PASSWORD_FILE`) | write the new password to the secret file (or env locally) → `docker compose --profile monitoring up -d metrics-mongo-user` (resets the password as root) → restart `metrics-exporter` | the user reads only `metrics_daily`, `plan_stats` and the `metrics_view_*` views; only the exporter breaks until the restart (`up{job="business"} == 0`), the API is unaffected |
| `MONGO_APP_PASSWORD` (user `MONGO_APP_USERNAME`) | api, events, worker, scheduler (`MONGO_URI`), `scripts/backup.sh` | `mongosh -u root` → `db.getSiblingDB("admin").changeUserPassword("<app user>", "<new>")` → update the secret store and deploy every service with the new `MONGO_URI` right away | open connections stay authenticated; new connections fail until the deploy, so do both in one step (or create a second app user with the same roles, deploy with it, then `dropUser` the old one for zero gap). The env var on the `mongo` container only seeds a fresh volume |
| `MONGO_ROOT_PASSWORD` | operators, the analytics-user setup job, restores | `db.getSiblingDB("admin").changeUserPassword("root", "<new>")` → secret store | none for the app (it never uses root) |
| `MONGO_ANALYTICS_PASSWORD` | the analytics read-only user (Grafana/Metabase data source) | `changeUserPassword("<analytics user>", "<new>")` → update the data source | dashboards fail until the data source has the new password |
| `REDIS_PASSWORD` | api, events, worker, scheduler (`REDIS_URL`), redis healthcheck | add the new password next to the old: `redis-cli ACL SETUSER default on '>new'` → deploy every service with the new `REDIS_URL` → remove the old: `ACL SETUSER default '<old'` → set `REDIS_PASSWORD` to the new value so a restart keeps it | none while both passwords are accepted; skipping the ACL step means rate limits, SSE and job enqueueing fail until every service has the new URL |
| `UMAMI_DB_PASSWORD` | Umami and its Postgres | `docker compose exec umami-db psql -U umami -c "ALTER USER umami WITH PASSWORD '<new>'"` → update the secret store → restart Umami | Umami collection pauses during the restart |
| `FACEBOOK_APP_SECRET` | legacy Facebook login (config only) | rotate in the Facebook app dashboard → deploy API | none |
| Google OAuth client (`GOOGLE_CLIENT_ID`) | sign-in, calendar | not a secret (it's public in the SPA); a new client needs new authorised origins and a rebuilt SPA | users may see Google's consent screen again |

After any rotation: `GET /health/ready` is `ok`, send yourself a test email (password reset) and watch the worker
logs for authentication errors.
