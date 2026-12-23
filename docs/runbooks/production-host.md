# Production on one host (Compose)

First deploy and day-to-day commands for the Compose-based options in
[deployment-options.md](../deployment-options.md): option E (everything on one server) and the app machines of
option A. Uses `docker-compose.yml` + `docker-compose.prod.yml`. Tested with an isolated project on a
laptop (all profiles; SPA, API, SSE idle check, ACME webroot, certificate hook, Redis AOF, Postfix relay, analytics
guards). The production run itself is part of the rehearsal (BR-10).

```sh
C="docker compose -f docker-compose.yml -f docker-compose.prod.yml --profile proxy --profile web --profile postfix --profile monitoring"
APP="api events worker scheduler"
```

## 1. Host

1. Ubuntu LTS or Debian, Docker Engine + the Compose plugin (≥ 2.24), unattended security upgrades, NTP on.
2. Firewall: 80 and 443 in from anywhere, 22 from admin IPs only, 25 **out** (Hetzner: ask support to unblock after
   the first invoice). Nothing else in.
3. DNS: `A`/`AAAA` for `APP_HOST` and `API_HOST` (and `GRAFANA_HOST` if public) → the host. Mail: PTR of the host IP
   = `MAIL_HOSTNAME` (default `mail.<MAIL_DOMAIN>`), `A` for that name, SPF `ip4:<host IP>`, DMARC; DKIM after step 4.
4. Clone the repository at the release tag; the images come from the registry (`IMAGE_TAG`) or are built by CI.

## 2. Settings

**Project `.env`** (next to the compose files, mode `0600`; Compose reads it for `${…}`):

```sh
IMAGE_TAG=<release tag>
APP_HOST=coresync.me
API_HOST=api.coresync.me
PROXY_PORT=443
PROXY_HTTP_PORT=80
CERTBOT_EMAIL=ops@coresync.me
SECRET_KEY=<openssl rand -base64 48>
MONGO_ROOT_PASSWORD=<openssl rand -hex 24>
MONGO_APP_PASSWORD=<openssl rand -hex 24>
MONGO_MONITOR_PASSWORD=<openssl rand -hex 24>
REDIS_PASSWORD=<openssl rand -hex 24>
METRICS_TOKEN=<openssl rand -hex 24>
GOOGLE_CLIENT_ID=<production client id>
MAIL_DOMAIN=coresync.me
DKIM_SELECTOR=cs1                      # any name; it becomes <selector>._domainkey.<domain>
ERROR_ALERT_EMAIL=ops@coresync.me
# a relay instead of our Postfix: APP_SMTP_HOST=<relay> APP_SMTP_PORT=587 APP_SMTP_SECURITY=starttls, no postfix profile
# analytics profile: UMAMI_DB_PASSWORD, UMAMI_APP_SECRET, MONGO_ANALYTICS_PASSWORD, METABASE_SESSION_SECRET
```

**App env file** `secrets/app.env` (`APP_ENV_FILE`; mode `0600`; every other app setting, template:
`backend/.env.example`). At least:

```sh
MFA_ENCRYPTION_KEY=<openssl rand -base64 48>       # each >= 32 characters, all different; keep them with the backups
CHAT_ENCRYPTION_KEY=<openssl rand -base64 48>       # passphrase: data encrypted with them is unreadable without them
WEBHOOK_ENCRYPTION_KEY=<openssl rand -base64 48>
EMAIL_FROM=CoreSync <no-reply@coresync.me>
BOUNCE_IMAP_HOST=…  BOUNCE_IMAP_PORT=993  BOUNCE_IMAP_USER=bounce@coresync.me  BOUNCE_IMAP_PASSWORD=…  BOUNCE_IMAP_SSL=true
SUPPORT_IMAP_HOST=… SUPPORT_IMAP_PORT=993 SUPPORT_IMAP_USER=support@coresync.me SUPPORT_IMAP_PASSWORD=… SUPPORT_IMAP_SSL=true
SUPPORT_AUTHSERV_ID=<authserv-id of the mailbox host>
APP_VERSION=<release tag>
```

`TRUST_PROXY`, `CORS_ORIGINS`, `APP_BASE_URL`, `API_BASE_URL` and the SMTP host are set by the override from
`APP_HOST` / `API_HOST` / `APP_SMTP_*`; a value for them in this file is ignored (Compose `environment` wins).

**Secret files** for monitoring, as in the override's comments: `secrets/metrics_token` (= `METRICS_TOKEN`),
`alertmanager_smtp_password`, `mongo_metrics_password`, `grafana_*`, plus `monitoring/alertmanager.prod.yml` from
its `.example`. `mkdir -m 700 secrets`; the files themselves `644` (the directory keeps other users out).

## 3. First start

```sh
$C pull                                    # or load the CI images for IMAGE_TAG
$C up -d --wait mongo redis
$C run --rm migrate
$C up -d --wait --no-build                 # proxy starts with a self-signed placeholder certificate
$C run --rm certbot issue                  # CERTBOT_STAGING=1 first if you want a dry run
$C exec proxy nginx -s reload
```

Then:

1. **DKIM:** `$C exec postfix cat /etc/opendkim/keys/$DKIM_SELECTOR.txt` → publish as
   `<selector>._domainkey.<MAIL_DOMAIN>` TXT. Check with a seed message (mail-tester or a Gmail/Outlook inbox:
   SPF, DKIM and DMARC `pass`), then the warm-up plan (E-11.03). `scripts/check_dkim.sh` is the local test only.
2. **Edge:** `PROD=1 IDLE_SECONDS=330 scripts/proxy_idle_check.sh` (SSE survives 5.5 min idle through
   `https://$API_HOST`); open `https://$APP_HOST`, sign up, open Today.
3. **Grafana** (if `GRAFANA_HOST` is set): add it to `CERTBOT_EXTRA_DOMAINS` before `issue` when its name is public,
   or place `/certs/$GRAFANA_HOST.crt|.key` yourself (private name, DNS-01). See
   [observability/grafana.md](../observability/grafana.md).
4. **Backups:** host cron `scripts/backup.sh` nightly to Object Storage plus a second provider, the provider's daily
   server image, and a restore drill now ([backup-restore.md](backup-restore.md)).
5. **Uptime:** an outside check (Uptime Kuma or similar at another provider) on `https://$API_HOST/health/ready`
   and `https://$APP_HOST/`: alerts from this host can't report this host being down.

## 4. Day to day

- **Deploy / roll back:** [deploy-rollback.md](deploy-rollback.md) with the `C` above; images come from CI with the
  production build args (the override's `web.build.args` when built here).
- **Certificates:** the `certbot` service renews twice a day; the proxy reloads every 12 h. Alert
  `TlsCertExpiringSoon` → [tls-cert.md](tls-cert.md).
- **Housekeeping timers** (daily, root cron or systemd timer, from the checkout): `scripts/prune_container_logs.sh`
  (rotated logs older than 30 days) and `scripts/prune_images.sh` (old image tags, dangling images, build cache older
  than 7 days, B-123). Neither touches volumes. Alerts `DiskSpaceLow` / `DiskSpaceCritical` / `DiskFillingUp` →
  [edge-host.md](edge-host.md).
- **Restarts:** every long-running service has `restart: unless-stopped`, so the stack returns after a reboot.
  One-offs (`migrate`, the user-creation jobs) don't.
- **Redis:** AOF on, `noeviction`, `maxmemory` `REDIS_MAXMEMORY` (400 MB) under a 512 MB limit
  ([redis.md](redis.md)).
- **Analytics tools** (`--profile analytics`): bound to `127.0.0.1` only,
  `ssh -L 3002:127.0.0.1:3002 -L 3003:127.0.0.1:3003 <host>`.
