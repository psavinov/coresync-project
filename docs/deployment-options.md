# Deployment options: where and how to run CoreSync in production

*Written after all 292 internal tasks (plans 01–16) were done and 34 of 36 known bugs were fixed.
**Revised** after the security review, simplification and observability tracks: a production-readiness
check of the Compose files (§0), Hetzner's 2026 price increases applied to option A, two new options (E: one server,
the cheapest and simplest; F: Render + Atlas, considered as the zero-server alternative), and a **typical and a
maximum** monthly price for every option and user tier (§9). The platform-by-platform capability table and budgets
in `plans/00-overview-run-deploy.md` §5 stay as they are. This document looks at the question
differently: it starts from **what the finished system actually runs**, then describes six complete deployment
designs (A–F), component by component, with a budget for each user-count tier.*

> **Prices** are rough list-price estimates in USD per month (EUR × 1.1), excluding VAT, startup credits and
> unusual egress. Cloud prices change often, so confirm them with each provider's calculator before you commit.
> The traffic model in §2 explains where the numbers come from. Hetzner, MongoDB Atlas, Render, OVHcloud and netcup
> prices were re-checked (sources at the end); DigitalOcean, AWS and Scaleway figures
> are older.

**Short answer.** Production deployment is possible on every option, and no improvement track changed the shape of
the system. The **managed options (B, C, D, F)** can go ahead as described. The **Compose-based options (A, E)** had
eight configuration gaps in the production Compose files (P1–P8 in §0.2): the app couldn't get several required
settings, the SPA domain was neither routed nor certified, the production mail server couldn't start, and Redis
couldn't write its data. **All eight are fixed** and were tested; the first deploy is in
`docs/runbooks/production-host.md`. **Cheapest with every feature: option E** (one Hetzner CX43, ≈ $35/month at
T1). **Simplest to deploy: also E** (one host, one `docker compose` command, the tested runbooks). **Simplest to run
without a server to patch: B** (DigitalOcean).

---

## 0. Production readiness check

### 0.1 What the improvement tracks changed for deployment

| Track (`plans/`) | State on `main` (e93537c) | Effect on deployment |
|------------------------------------|---------------------------|----------------------|
| Internal plans 01–16 (292 tasks) | ✅ done | components C1–C19 in §1 |
| Bugs (`Bugs/Known-Bugs.md`) | ✅ 39 of 39 fixed, among them B-012 (SSE threads), B-016 (Maps without consent), B-028 (Mongo/Redis auth) | B-016 no longer blocks the EU launch |
| Security review SR-01…SR-25 | ✅ signed off. Open findings are withheld in the repository | `docker-compose.prod.yml` (SF-029/033); the API refuses the committed secrets outside dev mode (SF-024); the Postfix relay is restricted (SF-028); `/metrics` needs `METRICS_TOKEN` |
| Simplification CS-01…CS-19 | ✅ done | none: no behaviour or infrastructure change, k6 p95 no worse |
| Observability OB-01…OB-22 | ✅ 21 done; OB-21 waits for the owner's sign-off | `--profile monitoring`: Prometheus (30 d / 8 GB, bearer token), Alertmanager, Grafana 13 (SSO, private host name through the proxy), 7 exporters. Costs ≈ 1.5–2 GB RAM and one proxy vhost |
| Beta readiness BR-01…BR-23 | ⬜ not started | rehearsal (BR-10), deliverability (BR-11), restore/rollback (BR-12), cost caps (BR-13) and go/no-go (BR-23) run **on the chosen platform**, so pick the platform first |
| External tasks (79, `Decomposition-external/`) | ⬜ not started | platform decision E-00.02, SSE spike E-00.03, DNS, CI/CD, IaC, production mail server, Stripe, Web Push, native apps |

### 0.2 Gaps found in the Compose production path, and their fixes

Found by running `docker compose -f docker-compose.yml -f docker-compose.prod.yml [--profile …] config` with
placeholder secrets, and by reading `proxy/`, `mail/entrypoint.sh` and `backend/src/config.py`. **Fixed**
and tested with an isolated Compose project (all profiles, production host names through `curl --resolve`).

| # | Gap (as it was) | Effect | Fix | Verified |
|---|-----------------|--------|-----|----------|
| **P1** | The app's environment was a fixed list with no `env_file`. `TRUST_PROXY`, `COOKIE_DOMAIN`, `WEBAUTHN_*`, `MFA_/CHAT_/WEBHOOK_ENCRYPTION_KEY`, `SMTP_USERNAME/PASSWORD`, `BOUNCE_IMAP_*`, `SUPPORT_IMAP_*` and `STORAGE_*` couldn't be set, and `SMTP_SECURITY` was hard-coded to `none` | Behind the proxy, all users shared **one rate-limit bucket** and the audit logs showed the proxy's IP. Bounce and support mailboxes weren't read. No authenticated relay | `x-prod-env` sets `TRUST_PROXY=true`, `CORS_ORIGINS`, `APP_BASE_URL`, `API_BASE_URL` (from `APP_HOST`/`API_HOST`) and the SMTP host/port/security (`APP_SMTP_*`, default our Postfix). The app services read every other setting from `APP_ENV_FILE` (default `secrets/app.env`, required). The base file's `SMTP_SECURITY` is now `${APP_SMTP_SECURITY:-none}` | ✔ the env in the api container; `/health/ready` ok |
| **P2** | The proxy had one server, `localhost`, with a self-signed certificate. It routed only api/events: no SPA, no :80 → :443 redirect, no ACME | The SPA wasn't reachable; certificates had to be copied in by hand | `proxy/18-app-vhosts.sh`: `APP_HOST` → `web:8080`, `API_HOST` → the API routes (now shared in `proxy/api-locations.conf`), and an HTTP server on 8080 (`PROXY_HTTP_PORT`, 80 in production) with the ACME webroot and the redirect. A new `certbot` service (`proxy/certbot.sh`): `run --rm certbot issue`, renewal twice a day, a deploy hook copies the certificate to `/certs`. `proxy/40-reload-certs.sh` reloads nginx every 12 h | ✔ SPA 200 over HTTP/2, API ready, events 401 (routed), `/metrics` 404, redirect 301, challenge file served, hook + reload switched the certificate; SSE idle check through the API host (`PROD=1 scripts/proxy_idle_check.sh`) |
| **P3** | The `web` build args were fixed to `http://localhost:8000` / `:8001` | A SPA built with `docker compose build web` called localhost | the override sets `REACT_APP_CORESYNC_SERVER` / `REACT_APP_EVENTS_SERVER` to `https://$API_HOST` and `VITE_RELEASE` to the tag | ✔ bundle and CSP `connect-src` contain the API host, no localhost left |
| **P4** | `--profile postfix` with the override failed: `service "postfix" depends on undefined service "mailpit"`. It would also have relayed to Mailpit with TLS off, trusted the gateway, used selector `local` and published 127.0.0.1:2525 | Our own mail server couldn't run from the production files | a postfix block: no Mailpit dependency, direct delivery (`MAIL_RELAYHOST` optional), TLS `may`, `MAIL_MYNETWORKS` (default `subnet`; several hosts: the app CIDRs), gateway not trusted, `DKIM_SELECTOR` (default `mail`), no published port, hardened (only the capabilities Postfix needs) | ✔ healthy; relays only for the compose subnet, direct delivery, DKIM key generated; the API's SMTP session to it accepted (`RSET`, nothing sent) |
| **P5** | Redis ran `redis-server --requirepass` only: no AOF and no `maxmemory`. **Worse than it looked:** with all capabilities dropped it ran as root without `DAC_OVERRIDE`, so it couldn't write the redis-owned `/data`, and even RDB snapshots failed | Every Redis restart lost all queued jobs. At 512 MB the container would be OOM-killed instead of refusing writes, and `RedisMemoryHigh` had nothing to measure | starts through the image entrypoint (chowns `/data`, drops to the `redis` user) with `--appendonly yes --appendfsync everysec --maxmemory ${REDIS_MAXMEMORY:-400mb} --maxmemory-policy noeviction` | ✔ `aof_enabled:1`, `rdb_last_bgsave_status:ok`, files owned by redis |
| **P6** | The `analytics` profile had no production block: ports 3002/3003 on all interfaces, no hardening, the committed local secrets accepted | The staff tools were exposed wherever the host firewall allowed | bound to `127.0.0.1` (SSH tunnel), hardened, Umami's Postgres on its own internal network, Metabase on the internal data network. Umami, the analytics Mongo user and Metabase refuse to start with the local secrets or without `METABASE_SESSION_SECRET` | ✔ ports on 127.0.0.1, Umami 200, Metabase healthy; all three guards refuse |
| **P7** | MongoDB is a single node in Compose | No automatic failover, no oplog for point-in-time restore | by design for T1; from T2 a 3-node replica set (option A) or a managed database | — |
| **P8** | No service had a restart policy | After a crash or a host reboot nothing came back | `restart: unless-stopped` on every long-running service; one-off jobs (`migrate`, user creation) stay `no` | ✔ |

Everything else checks out. Outside dev mode the API refuses to start without a strong `SECRET_KEY`, real store
passwords, `METRICS_TOKEN` and explicit `CORS_ORIGINS`, and `COOKIE_SECURE` defaults to on. The managed options set
the environment in their secret store and use their own ingress; for them only the production build args (P3)
matter, built in CI.

### 0.3 Launch gates that don't depend on the option

- **SF-035 and E-13.01–03:** the DPIA/RoPA and the legal review of the privacy policy and terms, before public
  sign-up.
- **BR-10 and BR-23:** a production rehearsal on the chosen option, then the go/no-go.

---

## 1. What has to be deployed

The production system is the same set of containers as the Compose stack (`docker-compose.yml`), plus a few
outside services. Every option below has to place **each** of these.

| # | Component | Image / source | Runs as | Needs | Talks to |
|---|-----------|----------------|---------|-------|----------|
| C1 | **SPA** (React PWA) | `coresync-web` (nginx + build, sends the CSP/security headers from `src/security/headers.js`) | static files, CDN-cacheable; `sw.js` must not be cached for long | TLS, custom domain `coresync.me`, response headers (CSP, HSTS) | browser → C3, C4 |
| C2 | **Edge / reverse proxy** | `coresync-proxy` (nginx, `proxy/default.conf`) or the platform's load balancer | 1–2 instances | HTTP/2, TLS, `/events/*` → C4 **unbuffered with ≥ 1 h read timeout**, everything else → C3, `/metrics` never public | C3, C4 |
| C3 | **API** | `coresync-api` (≈ 250 MB), gunicorn gthread | stateless, ≥ 2 instances from launch | 0.5–1 vCPU, 0.5–1 GB each; health `/health/live`, `/health/ready` | C8, C9, C10, C11 |
| C4 | **Events service** (live notifications, SSE) | `coresync-api` with `gunicorn -k gevent` (`events_app:app`) | long-lived connections; ≥ 1 instance (2 for HA) | ≈ 255 MB and ≤ 25 % CPU per 5,000 open streams (load test); idle timeout above the 20 s heartbeat | C9 (pub/sub), C8 |
| C5 | **Worker** (Dramatiq) | `coresync-worker` (≈ 1.8 GB: CPU-only torch + the local multilingual embeddings model) | always on, 1–N | **1.5–2 GB RAM**, 1 vCPU | C8, C9, C10, C11, outgoing HTTPS (webhooks) |
| C6 | **Scheduler** | `coresync-api` (`python -m jobs.scheduler`) | always on, 1–2 replicas (a Redis lock per fire time prevents double runs) | 0.25 vCPU, 256 MB | C9 → queues jobs for C5 |
| C7 | **Migrations** | `coresync-api` (`python -m migrations upgrade`) | one-off before each deploy (takes a lock, safe to rerun) | — | C8 |
| C8 | **MongoDB 7** | managed or `mongo:7` | authenticated, TLS off-host; replica set for HA and point-in-time recovery (the code needs no transactions, so a standalone server also works) | TTL indexes, GridFS (default avatar storage), 13 months of analytics events | — |
| C9 | **Redis 7** | managed (Redis/Valkey) or `redis:7` | rate limits, SSE pub/sub, **Dramatiq job broker**, scheduler locks | **persistence (AOF) and `noeviction`**: it holds queued jobs. `docker-compose.prod.yml` sets it (§0.2 P5); on managed Redis set it in the parameter group | — |
| C10 | **Outgoing mail** (SMTP) | own `coresync-postfix` (Postfix + OpenDKIM, I-11.14) **or** an SMTP relay | verification, reset, reminders, digests, weekly recap | SPF, DKIM, DMARC, matching reverse DNS (PTR); **port 25 outbound** for own Postfix, which most clouds block by default | internet |
| C11 | **Incoming mail** (IMAP) | any IMAP mailbox on the domain | bounces (`BOUNCE_IMAP_*`, VERP) and the support inbox (`SUPPORT_IMAP_*`) | two mailboxes, e.g. `bounce@` and `support@` | read by C5 |
| C12 | **Object storage** (S3 API) | optional | avatars with `STORAGE_BACKEND=s3` (default: GridFS in Mongo); off-site encrypted backups | CORS rule for the SPA origin; lifecycle rule expiring `u/*/avatar-upload/` after 1 day (unconfirmed uploads; the presigned PUT signs the declared length, SF-020) | C3, backup job |
| C13 | **Backups** | `scripts/backup.sh` (encrypted `mongodump` + deletion ledger) plus the managed database's PITR where available | nightly, copied off-site; monthly restore drill (`docs/runbooks/backup-restore.md`) | `BACKUP_PASSPHRASE` in the secret store | C8 → C12 |
| C14 | **Metrics and alerts** | Prometheus + Alertmanager + Grafana (`monitoring/`, 21 dashboards, 71 alert rules; production setup in `docs/observability/prometheus-production.md` and `grafana.md`: no published ports, 30 days / 8 GB, SSO), uptime checks | `GET /metrics` on C3/C4 with `METRICS_TOKEN`, worker metrics on :9191 | private network for scraping | C3–C5 |
| C15 | **Errors, CSP reports, product analytics** | built in (`error_events`, `csp_reports`, `events` → `metrics_daily`, `/admin/kpis`) | nothing extra | — | C8 |
| C16 | **Optional analytics tools** | Umami (+ Postgres), Metabase (read-only Mongo user) | staff-only, behind the IP allow-list or VPN | ≈ 1.5 GB RAM together | C8 |
| C17 | **Secrets** | platform secret store | `SECRET_KEY`, `MFA_/CHAT_/WEBHOOK_ENCRYPTION_KEY`, `VAPID_PRIVATE_KEY` (browser notifications), DB and Redis passwords, `METRICS_TOKEN`, `BACKUP_PASSPHRASE`, SMTP/IMAP credentials | rotation runbook: `docs/runbooks/secret-rotation.md` | — |
| C18 | **CI/CD and registry** | `make check`, `make image-scan` (Trivy + SBOM), deploy by image tag (`docs/runbooks/deploy-rollback.md`) | git host + container registry | — | — |
| C19 | **DNS and certificates** | `coresync.me` (SPA), `api.coresync.me` (API + `/events`) | same-site cookie (`COOKIE_DOMAIN`), `TRUST_PROXY=true` behind the edge | — | — |

**Still to come, not yet built (external tasks):** Stripe billing (incoming webhooks to C3), Capacitor apps (APNs/FCM), Google Calendar two-way sync. None of them changes the
architecture: they all add outgoing HTTPS from C3/C5 and one public webhook route.

**Browser notifications (C5, I-11.15):** built, off until `VAPID_PRIVATE_KEY` is set. The workers then need outgoing HTTPS to
`fcm.googleapis.com`, `*.push.services.mozilla.com`, `*.push.apple.com` and `*.notify.windows.com`; no other host is
ever called for push.

**AI coach (C5/C3):** the default `AI_PROVIDER=rules` is the in-house rule engine and costs nothing extra. A
self-hosted open-weight model (E-16.01) adds a CPU or GPU machine. A hosted LLM (E-16.02) needs the author's consent
and is estimated at well under €0.05 per active Premium user a month. `AI_DISABLED=1` is the kill switch.

**Before the first public deploy, on any option:** set `DEV_MODE=false`, `CORS_ORIGINS`, `APP_BASE_URL`, `API_BASE_URL`, `WEBAUTHN_RP_ID`, `TRUST_PROXY=true`,
`API_DOCS` unset, `METRICS_TOKEN`; turn on Redis AOF + `noeviction`; build the SPA with the production API URLs;
run `scripts/proxy_idle_check.sh` through the real edge (an SSE stream survives 5 min idle); run a restore drill;
import GeoNames for city search. On A and E, follow `docs/runbooks/production-host.md`. B-016 (Google Maps loaded without consent) is
fixed.

---

## 2. Traffic model behind the budgets

| Tier | Registered | Monthly active (MAU) | Daily active | Peak API req/s | Peak open SSE streams | Emails / month | MongoDB data |
|------|-----------:|---------------------:|-------------:|---------------:|----------------------:|---------------:|-------------:|
| **T1 Private beta** | 1k | 500 | 150 | ≈ 2 | ≈ 30 | ≈ 15k | 2–5 GB |
| **T2 Public launch** | 15k | 10k | 2.5k | ≈ 10–15 | ≈ 400 | ≈ 250k | 15–30 GB |
| **T3 Traction** | 80k | 50k | 12k | ≈ 50 | ≈ 2k | ≈ 1.2M | 80–150 GB |
| **T4 Growth** | 300k | 200k | 50k | ≈ 200 | ≈ 8k | ≈ 5M | 300–600 GB |

Assumptions: about 40 API calls per active user per day, with peak at 8× the average; about 15 % of daily users have
the app open at the peak hour; about 25 emails per MAU per month (reminders for users who chose email, digests,
weekly report, transactional mail); 1–2 MB per registered user, including 13 months of analytics events. Measured
headroom: the API held 200 req/s at p95 < 300 ms on a laptop stack (k6, I-12.18); one events container held 5,000
streams. The nightly matching job is limited by the database: 45k active users in 8 minutes on a laptop, so at T4 the
database tier needs real CPU.

**Typical and maximum prices.** Each budget gives a **typical** range for the middle of the tier. The side-by-side
in §9.1 adds a **maximum**: the realistic ceiling at the top of the tier (the upper user count of the table above).
The maximum assumes one size up for the database and app tiers, a staging environment at about 25 % of production,
all email through a paid relay wherever the option uses one, the optional analytics tools, and 10 % for egress, log
and storage overruns. It isn't a hard cap: set the budget alerts (E-00.07, BR-13) at 80 % of it.

**Capacity ceilings.** Every design also has a largest tier it can carry before it needs a redesign (not just more
or bigger instances). §9.2 lists them. These are estimates from the model above and the local load tests; confirm
them with `scripts/load` (k6) against staging (E-12.17, BR-10).

---

## 3. Option A: "Compose on European VPS" (Hetzner Cloud)

**Idea:** run the existing Docker images on a few European virtual machines, much like the local Compose stack. All
runbooks work unchanged. Maximum control, minimum spend. You operate MongoDB, Redis and mail yourself.

**Recommended host:** **Hetzner Cloud** (Nuremberg / Falkenstein, Germany; Helsinki as a second location). Why: an EU
company (no US CLOUD Act exposure), low prices for its shared-vCPU **CX** machines, 20 TB of traffic included, private
networks, firewalls, load balancers, S3-compatible Object Storage, and **port 25 can be unblocked on request** (after
the first paid invoice), so our own Postfix can send mail. Similar alternatives: OVHcloud, netcup, Scaleway Instances.

> **2026 price changes.** Hetzner raised Cloud prices twice in 2026: by about a third on 1 April (this applied to
> existing servers too), then on 15 June for new orders and rescales. In June, CX/CAX rose by 30–38 %, but
> dedicated-vCPU **CCX** and AMD **CPX** rose 2–3× (CCX23 4 vCPU/16 GB: €31.49 → €85.99; CCX33: €62.49 → €138.49).
> So option A now uses **CX** machines (CX33 4/8 GB €8.49, CX43 8/16 GB €15.99, CX53 16/32 GB €29.49) for app and
> database machines up to T3. Dedicated cores for the database come from CCX or from a dedicated Robot server
> (AX42 ≈ €97 plus a setup fee) joined over a vSwitch. CX43 is sometimes sold out: then use CX53, or CAX (ARM;
> needs `docker buildx --platform linux/arm64` images).

```
                    DNS (Hetzner DNS / Bunny DNS)        optional CDN for the SPA: Bunny.net (EU)
 Browser ──HTTPS──► Hetzner Load Balancer (TCP passthrough, :443)
                      │                       private network 10.0.0.0/16 (Cloud Firewall: only 443 + SSH from admin IPs)
                      ▼
   ┌─ app-1 ─────────────────────────────┐   ┌─ app-2 (from T2) ────────────────┐
   │ proxy (nginx, Let's Encrypt, HTTP/2)│   │ proxy · web · api ×2 · events     │
   │ web (SPA) · api ×2 · events         │   │ worker · scheduler (2nd replica)  │
   │ worker · scheduler                  │   └───────────────────────────────────┘
   └───────────────┬─────────────────────┘
                   ▼ private network (TLS + auth)
   ┌─ db-1/2/3 ────────────────────────────┐  ┌─ ops-1 ──────────────────────────────┐
   │ MongoDB 7 replica set (3 data nodes)  │  │ Prometheus · Grafana · Umami/Metabase │
   │ + Percona Backup for MongoDB (PITR)   │  │ postfix + OpenDKIM (port 25, PTR set) │
   │ Redis 7 (AOF, noeviction) on db-1     │  └──────────────────────────────────────┘
   └───────────────────────────────────────┘
   Backups → Hetzner Object Storage (S3) + 2nd copy at another provider · Uptime Kuma on a VPS at another provider
   Incoming mail (bounce@, support@): the domain's mailbox host over IMAP
```

| Component | How it's deployed in A |
|-----------|------------------------|
| C1 SPA | `coresync-web` container behind the proxy (keeps the CSP headers); optional Bunny CDN pull zone in front (≈ $1/month at this scale) |
| C2 Edge | Hetzner LB in **TCP mode** (no buffering or idle cut-off of SSE), TLS ended in our nginx `proxy` with Let's Encrypt; T1: no LB, the proxy listens directly |
| C3–C6 | T1: one machine, `docker compose` exactly as in the runbooks (that is option E, §7; first deploy: `docs/runbooks/production-host.md`). Production uses the hardened override: `docker compose -f docker-compose.yml -f docker-compose.prod.yml …` (`DEV_MODE` off, no published ports except the proxy, data stores on an internal network, dropped capabilities, read-only root filesystems, resource limits, log rotation; SF-029). Needs `METRICS_TOKEN` and the real secrets. T2+: the same images on 2+ app machines, deployed with **Kamal 2** (open source, zero-downtime container deploys over SSH) or Docker Swarm; worker gets its own machine at T3 |
| C7 | `docker compose run --rm migrate` / a Kamal pre-deploy hook |
| C8 MongoDB | self-managed replica set on 3 machines (T1: single node on the app machine), local NVMe or volumes, TLS + auth (B-028 setup), **Percona Backup for MongoDB** (open source) for continuous oplog backup and point-in-time restore to Object Storage, plus the nightly `scripts/backup.sh` |
| C9 Redis | `redis:7` with AOF and `noeviction` on a database machine; T3+: a replica + Sentinel |
| C10 Mail out | **own Postfix + OpenDKIM** (I-11.14) on the ops machine: port 25 unblocked, PTR = mail host name, SPF/DKIM/DMARC, gradual warm-up. Relay access (SF-028): `MAIL_MYNETWORKS` = the app machines' private addresses (e.g. `10.0.0.2/32 10.0.0.3/32`, or `subnet` when the app runs in the same compose network), port 25 **not** published to the internet (outbound only). `docker-compose.prod.yml` has the production postfix block (§0.2 P4). Fallback with author approval: an EU relay |
| C11 Mail in | the domain's mailbox provider (IMAP); self-hosting Dovecot isn't worth it |
| C12 Storage | GridFS (default); Hetzner Object Storage for backups (and avatars if wanted) |
| C14 Monitoring | `--profile monitoring` on the ops machine, scraping over the private network; Uptime Kuma at another provider (so it notices a Hetzner outage); alerts by email/Telegram |
| C16 Analytics | `--profile analytics` on the ops machine, reachable only over WireGuard/SSH tunnel |
| C17 Secrets | SOPS + age encrypted env files in the repo (or Kamal secrets), decrypted at deploy; files `0600` on the hosts |
| C18 CI/CD | any git host's CI builds and scans images → registry (GHCR or self-hosted) → deploy over SSH |

**Budget (A):**

Hetzner prices after 15 June 2026, EUR excl. VAT: each server + €0.50 IPv4; server backups +20 % of the server
price; volumes €0.057/GB; LB11 €7.49; Object Storage €5.99 (1 TB included).

| Tier | Machines (Hetzner, after the 2026 price changes) | Hosting / month | + Ops time / month |
|------|--------------------------------------------------|----------------:|-------------------:|
| T1 | one CX43, everything on it: **option E** (§7) | **$30–40** | 3–6 h |
| T2 | 2 app CX43 + 3 db CX33 (Mongo replica set + Percona Backup; Redis on db-1) + ops CX33 + LB11 + 200 GB volumes + backups + Object Storage (≈ €107–125) | **$115–150** | 8–15 h |
| T3 | 3 app CX43 + worker CX43 + 3 db CX53 (32 GB, shared vCPU) + ops CX43 + LB11 + 500 GB + backups (≈ €255–300) | **$280–330**; **$620–700** with dedicated-core db (3 × CCX33) | 12–20 h |
| T4 | 6 app CX53 + 2 worker CX43 + 3 db on dedicated Robot servers (AX42 class, 64 GB, vSwitch) + Redis CX33 + 2 LB + 1.5 TB + backups (≈ €720–860) | **$800–950**; **$1,350–1,550** with 3 × CCX43 instead of Robot | 20–30 h |

Shared-vCPU (CX) database machines are fine up to T2 and acceptable at T3 if the nightly matching job keeps to its
window. Watch CPU steal (node-exporter) and move the database to dedicated cores when steal stays above about 10 %.

**Pros:** cheapest multi-machine setup at every tier (roughly ⅓ of B/C up to T3); the Compose stack and all runbooks
are used as they are; fully in line with the in-house / open-source policy, including our own mail server; EU company
and EU data; no lock-in (moving away = copying containers and a dump).
**Cons:** you are the DBA, the on-call and the security patcher (OS updates, Mongo upgrades, replica-set failover
tests); no managed PITR (Percona Backup fills the gap, but you run it); no autoscaling (fine up to T3 if you size
ahead); bus factor of one or two people; mail reputation work is on you; no startup credit programme. **Price risk:**
Hetzner raised prices twice in 2026, and the April round applied to running servers.

---

## 4. Option B: "Managed PaaS on one provider" (DigitalOcean)

**Idea:** hand over servers, database operations and deploys to one simple provider, and keep the same containers.
This is the option the overview recommended, developed here component by component.

**Recommended host:** **DigitalOcean**, region **FRA1** (Frankfurt) or **AMS3**. Why: App Platform runs our containers
as services, workers, pre-deploy jobs and path-routed components on one domain; **genuine managed MongoDB** (replica
set, automated backups, point-in-time restore) and managed Valkey come from the same bill; predictable flat prices;
one person can run it. Limits: DigitalOcean blocks outgoing SMTP ports, so mail goes through a relay on port 2525 or
587; long-lived SSE through App Platform must be verified with the spike below.

```
 Browser ──HTTPS──► App Platform ingress (managed TLS, coresync.me + api.coresync.me)
                      ├─ /            → web (coresync-web, 1 small instance; CDN in front)
                      ├─ /api/*       → api      (2+ instances, autoscale on CPU, dedicated containers from T3)
                      └─ /events/*    → events   (1–4 instances)   ← verify stream duration (spike)
                    App Platform workers: worker (2 GB+), scheduler ×1–2 · PRE_DEPLOY job: migrate
                      │  VPC (trusted sources only)
                      ├─ Managed MongoDB 7: 3-node replica set, daily backups + 7-day PITR
                      ├─ Managed Valkey (Redis-compatible): noeviction, persistence on
                      └─ Spaces (S3) + Spaces CDN: avatars, encrypted off-site dumps
 Mail out: SMTP relay on :2525/587 (Amazon SES eu-west-1, or our own Postfix on a VPS outside DO)
 Mail in: domain mailbox host (IMAP) · Monitoring: DO Insights + Prometheus/Grafana worker · Uptime: DO Uptime checks
```

| Component | How it's deployed in B |
|-----------|------------------------|
| C1 SPA | `coresync-web` as a small service (keeps the CSP headers); the free static-site component only if its headers config can carry the CSP |
| C2 Edge | App Platform's ingress: TLS, path routing to components (replaces our nginx). **Spike first:** `scripts/proxy_idle_check.sh` against `/events`. If streams are cut early, the client reconnects with `Last-Event-ID` (works, but more reconnects); otherwise run `events` on a Droplet or DOKS behind a DO Load Balancer (idle timeout configurable) |
| C3/C4 | App Platform services from DOCR images; health checks on `/health/ready`; autoscaling on dedicated-CPU containers |
| C5/C6 | App Platform **worker** components (no ingress). Worker on a 2 GB+ size because of the embeddings model |
| C7 | **PRE_DEPLOY job** component: the deploy stops if migrations fail |
| C8 | DO Managed MongoDB, 3 nodes from T2 (single node at T1), private VPC, TLS on by default |
| C9 | DO Managed Valkey (works with Dramatiq and redis-py); eviction policy `noeviction` |
| C10 | **Amazon SES** (EU, SMTP interface on 2525/587, ≈ $0.10 per 1,000 emails) **or**, to stay in-house, our Postfix image on a small VPS where port 25 is allowed (e.g. Hetzner), reached over a WireGuard tunnel with `MAIL_MYNETWORKS` = the tunnel addresses of the app (the image has no SMTP AUTH, so it must never accept relay from public addresses; SF-028). Either way: SPF/DKIM/DMARC on the domain |
| C11 | domain mailbox host (IMAP) for `bounce@` / `support@`; with SES, bounces are also delivered to the bounce mailbox |
| C12 | Spaces ($5 for 250 GB + 1 TB egress) with a CORS rule for the SPA origin |
| C13 | managed PITR, plus the nightly `scripts/backup.sh` as an App Platform scheduled job → Spaces (second copy outside DO) |
| C14 | DO Insights + alert policies (CPU, memory, restarts); Prometheus + Grafana as a worker component scraping internal service URLs with `METRICS_TOKEN`; DO Uptime checks on `/health/ready` |
| C16 | Umami/Metabase as optional worker components with an internal-only route, or skip |
| C17 | App Platform encrypted env vars (type SECRET); App Spec in git (IaC), applied with `doctl apps update` |
| C18 | CI → DOCR (container registry) → `doctl` deploy by tag; rollback = previous deployment in one click |

**Budget (B):**

| Tier | Main items | Hosting / month | + Ops time / month |
|------|-----------|----------------:|-------------------:|
| T1 | web $5, api 1 GB $12, events $5, worker 2 GB $25, scheduler $5, Mongo single node 2 GB $30, Valkey $15, Spaces $5, SES ≈ $2 | **$90–110** | 1–3 h |
| T2 | api 2 × 2 GB $50, events 2 × 1 GB $24, worker 2 × 2 GB $50, scheduler $5, web $5, Mongo 3-node 4 GB ≈ $150–180, Valkey HA $30, Spaces + CDN $10, SES $25, registry $5, monitoring $12 | **$350–420** | 2–5 h |
| T3 | api 3–4 dedicated, events 2, worker 3, Mongo 3-node 8 GB ≈ $350, Valkey 4 GB $60, SES $120, storage $20 | **$850–1,100** | 4–6 h |
| T4 | api 6–8 dedicated (autoscaled), events 4, worker 4–6, Mongo 3-node 32 GB ≈ $900–1,100, Valkey 8 GB $120, SES $500, storage + CDN $50 | **$2,100–2,700** | 6–10 h |

**Pros:** the least operations work for a real HA setup; genuine MongoDB with point-in-time restore; pre-deploy
migrations, rollbacks and autoscaling built in; one invoice; containers and data stay portable (plain images, plain
`mongodump`); DigitalOcean Hatch credits for startups.
**Cons:** 2–3× the cost of A; US company (EU region, but CLOUD Act exposure; check this against the DPIA);
App Platform SSE behaviour must be proven first; outgoing SMTP blocked (relay needed, which breaks the in-house mail
default unless you add a VPS); limited network control and observability compared with A or C; managed Mongo prices
rise steeply in larger sizes.

---

## 5. Option C: "Hyperscaler, fully managed and autoscaled" (AWS)

**Idea:** build for scale and investor due diligence from the start: managed everything, infrastructure as code,
autoscaling per component, with startup credits paying the bill for the first 1–2 years.

**Recommended host:** **AWS**, region **eu-central-1** (Frankfurt), or **eu-south-2** (Spain)
once every service below is confirmed there; **MongoDB Atlas on AWS** bought through the AWS Marketplace (on the AWS
bill, so credits apply). Why: the most complete set of managed services (CDN with header policies, ALB with
4,000 s idle timeout for SSE, Fargate, ElastiCache, SES, Secrets Manager); AWS Activate credits (up to $100k for
funded startups); a familiar choice for investors and enterprise customers. Atlas rather than DocumentDB because
DocumentDB isn't fully MongoDB-compatible.

```
 Browser ─► CloudFront (coresync.me, S3 origin, Response Headers Policy = CSP/HSTS, sw.js no-cache)
    └────► Route 53 → ALB (api.coresync.me, ACM cert, idle timeout 3600 s, optional AWS WAF)
              ├─ /events/* → target group "events" (Fargate, 2+, scale on connections)
              └─ /*        → target group "api"    (Fargate, 2+, scale on CPU / request count)
            ECS Fargate (ARM64/Graviton): worker (scale on queue depth), scheduler ×2, migrate (one-off task in CD)
              │ VPC, 2 AZs, security groups; no NAT gateway: public subnets + SGs, or one NAT instance
              ├─ MongoDB Atlas (AWS, same region): M10 → M40, continuous backup + PITR, VPC peering / PrivateLink
              ├─ ElastiCache for Valkey: primary + replica, noeviction
              ├─ S3: avatars · backups bucket with Object Lock + lifecycle to Glacier
              ├─ SES (SMTP 587, eu-central-1), custom MAIL FROM; dedicated IP later
              └─ Secrets Manager → ECS task secrets · CloudWatch Logs (30 d) + Container Insights + alarms → SNS
 Mail in: domain mailbox host or Amazon WorkMail (IMAP) · Metrics: self-hosted Prometheus/Grafana on Fargate (EFS)
 IaC: Terraform (or CDK) · CI: OIDC → ECR (Trivy scan) → ECS rolling / blue-green deploy
```

| Component | How it's deployed in C |
|-----------|------------------------|
| C1 SPA | S3 + CloudFront; CSP/HSTS from a Response Headers Policy (copied from `src/security/headers.js`); long cache for hashed assets, no-cache for `index.html` and `sw.js` |
| C2 Edge | ALB with path rules, idle timeout raised to 3,600 s for SSE; ACM certificates; WAF optional (≈ $10–30 / month) |
| C3/C4 | ECS Fargate services on Graviton (build **multi-arch images**: `docker buildx --platform linux/amd64,linux/arm64`); target-tracking autoscaling |
| C5/C6 | Fargate worker (1 vCPU / 3 GB) scaled on a CloudWatch metric of the Dramatiq queue depth; scheduler with 2 tasks (Redis lock) |
| C7 | `aws ecs run-task` with the new image before the service update, in the pipeline |
| C8 | Atlas M10 (T1–T2) → M30 (T3) → M40 (T4), 3-node replica set, continuous backup with PITR, private peering |
| C9 | ElastiCache for Valkey, `cache.t4g.small` + replica → `m7g.large` at T4; parameter group `maxmemory-policy noeviction` |
| C10 | **SES** (SMTP interface, port 587): leave the sandbox, set DKIM/SPF/DMARC and a custom MAIL FROM domain. Our VERP bounce handling keeps working through the IMAP bounce mailbox; SES's SNS notifications are an optional extra |
| C11 | domain mailbox host or WorkMail (≈ $4 per mailbox) for `bounce@` / `support@` |
| C12 | S3 (`STORAGE_BACKEND=s3`, bucket CORS for the SPA origin) |
| C13 | Atlas PITR + nightly `scripts/backup.sh` as a scheduled Fargate task (EventBridge Scheduler) → S3 with Object Lock (immutable) |
| C14 | CloudWatch alarms (5xx, latency, task restarts, queue depth) → SNS email; Prometheus + Grafana self-hosted on Fargate with EFS (cheaper than Amazon Managed Prometheus/Grafana at this size); Route 53 health checks |
| C16 | optional Fargate tasks behind an internal ALB / VPN |
| C17 | Secrets Manager (≈ $0.40 per secret) injected as task secrets |
| C18 | GitHub Actions (or similar) with OIDC → ECR (image scanning) → ECS deploy; Terraform plans reviewed in PRs |

**Budget (C):**

| Tier | Main items | Hosting / month | + Ops time / month |
|------|-----------|----------------:|-------------------:|
| T1 | Fargate api 0.5 vCPU/1 GB + events 0.25/0.5 + worker 1/3 + scheduler (≈ $75), ALB $20, Atlas Flex/M10 $15–60, ElastiCache micro $12, public IPv4 ≈ $15, CloudWatch $10, S3/CloudFront $2, SES $2, Secrets $4 | **$160–220** | 4–8 h (initial IaC: several days) |
| T2 | api 2 × 1/2, events 2 × 0.5/1, worker 2 × 1/3, scheduler 2 (≈ $210), ALB $25, Atlas M10–M20 $60–150, ElastiCache small + replica $50, CloudWatch $30, SES $25, IPv4 $25, misc $20 | **$450–560** | 4–8 h |
| T3 | api 4, events 2, worker 3 (≈ $400), ALB $40, Atlas M30 ≈ $400, ElastiCache medium HA $100, CloudWatch $60, SES $120, WAF $20, misc $40 | **$1,100–1,300** | 6–10 h |
| T4 | api 6–10, events 4, worker 4–6 (≈ $750), ALB $80, Atlas M40 + backup ≈ $850, ElastiCache m7g.large HA $250, CloudWatch $150, SES $500 (+ dedicated IP $25), CloudFront $50, misc $100 | **$2,600–3,100** | 8–12 h |

**Pros:** scales furthest without redesign (autoscaling per component, multi-AZ); strongest managed building blocks
and security tooling (WAF, IAM, KMS, GuardDuty); credits can make the first 12–24 months nearly free; Atlas gives the
best MongoDB operations (PITR, performance advisor, online resize); a familiar setup for due diligence and
enterprise customers.
**Cons:** the most expensive at list price and the most complex: a week or more of Terraform before the first deploy;
hidden fixed costs (ALB, public IPv4, NAT if used, CloudWatch ingestion); several services to understand; US
company; the furthest from the in-house policy (SES instead of our own Postfix); harder to leave later (IAM, ALB
rules and SES setup don't transfer).

---

## 6. Option D: "EU-sovereign managed cloud" (Scaleway)

**Idea:** managed services like B and C, but entirely from a European provider. Useful when "EU data, EU company"
becomes a selling point (B2B wellbeing programmes, public sector, privacy-minded users) or is required by the DPIA.

**Recommended host:** **Scaleway** (Paris `fr-par` or Amsterdam `nl-ams`). Why: a French company with managed
Kubernetes (Kapsule: free control plane), **Managed MongoDB**, Managed Redis, S3 Object Storage with a low-cost
archive class, **Transactional Email (TEM)** for outgoing mail, Secret Manager, Container Registry and Cockpit (managed
Grafana metrics and logs), so almost everything is native, including email. Check before committing: the Managed
MongoDB version (we need 7.x) and its backup/PITR terms.

```
 Browser ─► Scaleway Load Balancer (TCP or HTTP with long timeouts) ─► Kapsule cluster (2–6 nodes, autoscaling pool)
              ingress-nginx (our proxy config: /events unbuffered, 1 h timeout) → Deployments:
              web · api (HPA) · events (HPA) · worker · scheduler ×2 · Job: migrate (Helm pre-upgrade hook)
              │ Private Network
              ├─ Managed MongoDB (replica set, automated backups)
              ├─ Managed Redis (HA), noeviction
              ├─ Object Storage (S3): avatars; backups in the Glacier class
              ├─ Transactional Email (SMTP relay, 587/2587), DKIM/SPF/DMARC
              └─ Secret Manager → Kubernetes secrets (External Secrets) · Cockpit: Prometheus remote_write + logs
 Mail in: domain mailbox host (IMAP) · IaC: Terraform (Scaleway provider) + Helm chart for the app
```

| Component | How it's deployed in D |
|-----------|------------------------|
| C1 SPA | `coresync-web` Deployment behind the ingress (CSP headers); Edge Services (CDN) in front, optional |
| C2 Edge | Scaleway LB → ingress-nginx using our `proxy/default.conf` rules (unbuffered `/events`, long read timeout). Not Serverless Containers for `events` (request time limits) |
| C3–C6 | Kubernetes Deployments from one Helm chart; HPA on CPU for `api`, on connections for `events`; worker node with ≥ 4 GB free for the embeddings model |
| C7 | Helm `pre-upgrade` hook Job running migrations |
| C8 | Scaleway Managed MongoDB, 3-node replica set from T2; nightly `scripts/backup.sh` CronJob as a second, provider-independent backup |
| C9 | Scaleway Managed Redis (HA cluster), `noeviction` |
| C10 | **TEM** (EU, low per-email price, dedicated IP optional). Or our Postfix after asking Scaleway to unblock SMTP on an instance, with `MAIL_MYNETWORKS` = the cluster's private network (SF-028) |
| C11 | domain mailbox host (IMAP) |
| C12/C13 | Object Storage (Standard for avatars, Glacier class for old backups) |
| C14 | Cockpit (managed Grafana; our Prometheus scrapes in-cluster and sends with remote_write); Uptime Kuma outside the provider |
| C17/C18 | Secret Manager + External Secrets Operator; Container Registry; CI deploys with `helm upgrade` |

**Budget (D):**

| Tier | Main items | Hosting / month | + Ops time / month |
|------|-----------|----------------:|-------------------:|
| T1 | 1–2 nodes (4 vCPU / 8–16 GB), LB, Managed MongoDB small single node, Managed Redis small, Object Storage, TEM, registry | **$110–170** | 3–6 h |
| T2 | 3 nodes, LB, Mongo 3-node small, Redis HA, storage, TEM ≈ $60, Cockpit | **$300–450** | 4–8 h |
| T3 | 4–5 nodes (autoscaling pool), Mongo 3-node medium, Redis HA medium, storage, TEM | **$700–1,000** | 6–10 h |
| T4 | 6–10 nodes, Mongo 3-node large, Redis large, TEM with dedicated IP, storage + CDN | **$1,700–2,500** | 8–12 h |

*D has the widest price ranges: Scaleway's managed MongoDB and node prices vary more by size class than the others.
Get a quote at T2 sizing before deciding.*

**Pros:** managed database, cache, email and Kubernetes from one **EU** company (strongest GDPR / sovereignty
story, no US parent); prices between A and B/C; Kubernetes + Helm is portable to any other cloud later; native
transactional email; startup programme credits.
**Cons:** Kubernetes is a skill to learn and keep up with (cluster upgrades, ingress, HPA tuning); a smaller ecosystem
and community than AWS/DO; Managed MongoDB is newer than Atlas (check version, PITR, failover behaviour); Cockpit
pricing for custom metrics and logs needs watching; fewer regions (no Spain).

---

## 7. Option E: "One server, everything on it" (cheapest and simplest)

**Idea:** run the whole hardened Compose stack on **one** shared-vCPU VPS, with every feature: API, events, worker
with the embeddings model, scheduler, MongoDB, Redis, our own Postfix, Prometheus/Alertmanager/Grafana and, if wanted,
Umami/Metabase. This is the stack the runbooks test locally, started with one command:

```sh
docker compose -f docker-compose.yml -f docker-compose.prod.yml \
  --profile proxy --profile web --profile monitoring --profile postfix up -d --wait
```

It's the **cheapest way to run every feature**, and the **simplest to deploy and to reason about**: one machine,
one bill, one firewall, no load balancer, no IaC, and backups are a cron line. The price is **no high availability**.
A host failure means minutes to hours of downtime, recovered from Hetzner's daily server image or a restore
(`docs/runbooks/backup-restore.md`). That's acceptable for a private beta and a cautious public launch, but not
beyond T2.

**Recommended host:** **Hetzner Cloud CX43** (8 shared vCPU, 16 GB, 160 GB NVMe, 20 TB traffic, €15.99) for T1.
**Rescale to CX53** (16 vCPU, 32 GB, 320 GB, €29.49) for T2: one click and a reboot, with the disk kept. Location
Nuremberg or Falkenstein. Alternatives on similar terms: **OVHcloud VPS-4** (8 vCores, 24 GB, ≈ $23; check
outgoing port 25 and the PTR setup first), **netcup RS** (dedicated cores, 12-month contract, about €40 for
RS 2000 G12.5), or Hetzner **CAX** (ARM, needs arm64 images).

```
 Browser ─HTTPS─► CX43 / CX53   Hetzner Cloud Firewall: 80/443 in · 22 from admin IPs only · 25 out
                   proxy (nginx: coresync.me → web, api.coresync.me → api / events, GRAFANA_HOST → grafana;
                          Let's Encrypt via certbot, :80 → :443)
                   web · api (2 gunicorn workers) · events · worker · scheduler · migrate (one-off)
                   mongo (single node, auth) · redis (AOF, noeviction)              ← internal network only
                   postfix + OpenDKIM (port 25 outbound, PTR = mail host name, SPF/DKIM/DMARC)
                   prometheus · alertmanager · grafana · exporters                   ← no published ports
                   umami · metabase (optional, SSH tunnel only)
   cron: scripts/backup.sh nightly → Hetzner Object Storage, plus a 2nd copy at another provider
   Hetzner server backups (daily image, 7 kept) · uptime check from outside Hetzner · IMAP host for bounce@ / support@
```

**Memory fit** (the production `mem_limit`s): app tier ≈ 5 GB (api 1, events 0.5, worker 3, scheduler 0.25,
web + proxy 0.25), MongoDB 2 GB, Redis 0.5 GB, monitoring ≈ 2 GB, Postfix 0.1 GB, analytics tools ≈ 1.5 GB. That's
≈ 11 GB of limits on 16 GB, and the real RSS is lower. On CX53, raise MongoDB to 8–12 GB: its WiredTiger cache is
about half the limit minus 1 GB, and a working set that fits the cache is what keeps the database fast.

| Component | How it's deployed in E |
|-----------|------------------------|
| C1/C2 | `web` + `proxy` with the production vhosts and the `certbot` service (P2, P3); no LB, no CDN needed until T2 |
| C3–C7 | the hardened override as is, plus the app env file (P1); deploy and rollback by image tag (`docs/runbooks/deploy-rollback.md`) |
| C8/C9 | single-node MongoDB with auth (B-028); Redis with AOF + `noeviction` (P5); data volumes on the local NVMe |
| C10/C11 | `--profile postfix` (production block, P4), port 25 unblocked, PTR set, gradual warm-up (E-11.01–03); IMAP mailbox host |
| C12/C13 | GridFS for avatars; `scripts/backup.sh` nightly to Object Storage + a second provider; Hetzner server backups; monthly restore drill |
| C14 | `--profile monitoring` on the same host; Grafana through the proxy (`GRAFANA_HOST`, SSO); Alertmanager emails through our Postfix **and** an outside uptime check (a dead host can't alert about itself) |
| C16 | `--profile analytics` (loopback only, SSH tunnel, P6), or not at all |
| C17/C18 | `secrets/` files and the env file `0600` on the host, kept in git encrypted with SOPS + age; CI builds and scans images, pushes to a registry, then `ssh host 'IMAGE_TAG=… docker compose … up -d'` |

**Optional, even simpler to operate: Coolify or Dokploy.** Both are open source and self-hosted on the same server.
They add a web UI, git-push deploys of a Compose file, their own Let's Encrypt handling and scheduled database
backups. Not needed for certificates: the production Compose files already issue and renew them (`certbot`
service). Both put Traefik in front of our nginx, so run
`scripts/proxy_idle_check.sh` to prove SSE streams survive. Cost: €0, plus ≈ 0.5 GB RAM.

**Budget (E):**

| Tier | Machine and extras | Typical / month | Max / month | + Ops time / month |
|------|--------------------|----------------:|------------:|-------------------:|
| T1 (≤ 1k registered, 500 MAU) | CX43 €15.99 + backups €3.20 + IPv4 €0.50 + Object Storage €5.99 + small outside VPS for Uptime Kuma ≈ €4–5 | **$30–40** | **$55** (+ CX33 staging, mailbox host, analytics tools) | 3–6 h |
| T2 (≤ 15k registered, 10k MAU) | CX53 €29.49 + backups €5.90 + 100 GB volume €5.72 + IPv4 + Object Storage + uptime | **$50–65** | **$95** (+ staging, a CX33 MongoDB secondary + arbiter for a warm standby) | 6–10 h |
| T3+ | not advised: one machine can't give HA, and the nightly matching shares the CPUs with the API. Move to A, B or D | — | — | — |

**Capacity ceiling:** a CX43 handles about **3–5k MAU** (it runs out of MongoDB cache first, then shared CPU
during the nightly matching). A CX53 handles about **15–20k MAU**, so the top of T2. Both are estimates: confirm
with k6 on the real machine (BR-10).

**Pros:** the lowest price for every feature (≈ $0.005 per MAU at T2); the fewest moving parts; exactly the setup
that was load-tested, security-reviewed and documented; fully in-house (own Postfix, own monitoring); EU company and
EU data; moving to A later means adding machines, not rebuilding.
**Cons:** a single point of failure (no HA, and restore time is the outage); you patch the OS and Docker; manual
vertical scaling only; monitoring on the same host as what it watches (the outside uptime check is required);
exposed to Hetzner price changes; bus factor of one.

---

## 8. Option F: "Zero servers, simplest PaaS" (Render + MongoDB Atlas), considered

**Idea:** no machines at all. Render runs the containers (web services, background workers, a pre-deploy command,
cron jobs) from a `render.yaml` in git, MongoDB Atlas (Frankfurt) is the database, and mail goes through a relay.
This is the simplest developer experience on the market, so it was checked as the "simplest" candidate.

| Component | How it's deployed in F |
|-----------|------------------------|
| C1/C2 | Render static site with custom headers for the CSP (from `src/security/headers.js`); Render's edge does TLS and HTTP/2 |
| C3/C4 | web services `api` and `events` (separate subdomains, or one service with `/events` routed by our proxy as a private service). **Spike first:** stream duration and buffering on Render's edge (E-00.03) |
| C5/C6/C7 | background workers `worker` (2 GB+ plan for the embeddings model) and `scheduler`; `preDeployCommand: python -m migrations upgrade` |
| C8 | **MongoDB Atlas** Flex (≤ $30/month cap) for T1, M10 ($57) from T2, M30 (≈ $390) at T3, M40 at T4; PITR from M10 |
| C9 | Render Key Value (Valkey) on a paid plan (persistence), `maxmemory-policy noeviction` |
| C10/C11 | SES or Scaleway TEM through SMTP 587 (needs P1-style variables in Render's env groups, which is easy there); IMAP mailbox host |
| C12/C13 | Hetzner Object Storage or Cloudflare R2 (S3 API); Atlas backups + `scripts/backup.sh` as a Render cron job |
| C14 | Prometheus + Grafana as private services with disks, scraping by Render's internal host names; Render metrics |

**Budget (F):** T1 **$75–130** · T2 **$300–420** · T3 **$850–1,200** · T4 **$2,200–3,000** (Render prices
instances by plan: Starter 512 MB ≈ $7, Standard 2 GB ≈ $25, Pro 4 GB ≈ $85, plus the workspace fee; Key Value prices
for 1 GB plans and up dropped 20–45 % on 1 October 2026; then add Atlas and the relay).

**Verdict:** as simple to run as B, but spread over **three or four vendors** (Render, Atlas, the mail relay,
object storage), with a US company for compute **and** the database, no own Postfix, and the SSE behaviour still to
prove. B gives the same "no servers" experience with native MongoDB, Valkey and Spaces on one bill. So F stays a
fallback: choose it only if Render's workflow is a strong team preference.

---

## 9. Side-by-side

### 9.1 Monthly hosting budget by tier (USD, list prices): typical and maximum

Typical = middle of the tier; **max** = the top of the tier with the reserves defined in §2 (one size up, staging,
full relay email, analytics tools, +10 %). Startup credits are not subtracted.

| Tier | **E** One server | **A** Hetzner multi-VPS | **B** DigitalOcean PaaS | **C** AWS + Atlas | **D** Scaleway | **F** Render + Atlas |
|------|-----------------:|------------------------:|------------------------:|------------------:|---------------:|---------------------:|
| T1 Private beta (1k reg / 500 MAU), typical | **$30–40** | = E | $90–110 | $160–220 | $110–170 | $75–130 |
| T1 max | **$55** | = E | $140 | $280 | $210 | $160 |
| T2 Public launch (15k reg / 10k MAU), typical | **$50–65** (no HA) | $115–150 | $350–420 | $450–560 | $300–450 | $300–420 |
| T2 max | **$95** | $190 | $520 | $700 | $560 | $520 |
| T3 Traction (80k reg / 50k MAU), typical | — | $280–330 (shared db) · $620–700 (dedicated db) | $850–1,100 | $1,100–1,300 | $700–1,000 | $850–1,200 |
| T3 max | — | $850 | $1,350 | $1,550 | $1,250 | $1,450 |
| T4 Growth (300k reg / 200k MAU), typical | — | $800–950 (Robot db) · $1,350–1,550 (CCX db) | $2,100–2,700 | $2,600–3,100 | $1,700–2,500 | $2,200–3,000 |
| T4 max | — | $1,800 | $3,300 | $3,800 | $3,100 | $3,600 |
| Ops time / month (T2) | 6–10 h | 8–15 h | **2–5 h** | 4–8 h | 4–8 h | 2–5 h |
| Hosting cost per MAU at T2 (typical) | **≈ $0.006** | ≈ $0.013 | ≈ $0.04 | ≈ $0.05 | ≈ $0.04 | ≈ $0.036 |

What drives the maximum: in **C, B and F** it's relay email at T3–T4 (SES ≈ $0.10 per 1,000: 5M emails ≈ $500 a
month), plus the managed database's next size (Atlas M30 → M40, DO Mongo 8 → 16 GB). In **A and E** it's the
database moving to dedicated cores. Own Postfix keeps email at ≈ $0 marginal cost on A and E.

**Same for every option (add on top):** domain ≈ $1–2 / month; mailbox host for `bounce@` / `support@` $0–6;
CI minutes (the free tier is usually enough until T3); a second off-site backup copy $1–10; Stripe fees once billing
ships (per transaction, not hosting). Once the native apps ship: the Apple Developer Program ($99 a year, ≈ $8 a
month) and Google Play ($25 once). Web Push (VAPID) is free. AI coach: $0 with the rule engine; a self-hosted model on
CPU is a CX53-class machine (≈ $35), on a GPU server ≈ $200+; a hosted LLM (consent-gated) is a few dollars at T2.

### 9.2 Capabilities and trade-offs

| | **E** One server | **A** Hetzner VPS | **B** DigitalOcean PaaS | **C** AWS + Atlas | **D** Scaleway | **F** Render + Atlas |
|-|------------------|-------------------|-------------------------|-------------------|----------------|----------------------|
| Time to first production deploy | **1 day** (Compose as is, `production-host.md`) | 1–2 days | 2–3 days (App Spec + spike) | 1–2 weeks (Terraform) | 4–7 days (Terraform + Helm) | 2–3 days (`render.yaml` + spike) |
| Largest tier without redesign | T2 (≈ 15–20k MAU on CX53) | T4 and beyond (add machines) | T4 and beyond | well beyond T4 | T4 and beyond | T4 |
| High availability | ✗ | ✔ (self-run) | ✔ | ✔ multi-AZ | ✔ | ✔ |
| MongoDB HA + point-in-time restore | ✗ (nightly dumps + daily images) | self-run (replica set + Percona Backup) | ✔ managed | ✔ managed (Atlas, best tooling) | ✔ managed (verify PITR) | ✔ Atlas (from M10) |
| Autoscaling | ✗ | ✗ (size ahead) | ◐ dedicated containers | ✔ per component | ✔ HPA + node pool | ◐ higher plans |
| SSE (long-lived streams) | ✔ full control | ✔ full control | ◐ verify first | ✔ ALB 3,600 s | ✔ ingress-nginx | ◐ verify first |
| Outgoing mail | ✔ **own Postfix** (port 25 on request) | ✔ **own Postfix** | relay (SES or own Postfix elsewhere) | SES | TEM (or own Postfix after unblock) | relay |
| In-house / open-source policy fit | ✔✔ | ✔✔ | ◐ | ◐ (most managed services) | ◐ | ✗ (most managed, several vendors) |
| EU company, EU data | ✔ | ✔ | ✗ US company, EU region | ✗ US company, EU region | ✔ | ✗ US companies, EU region |
| Vendors on the bill | 1 (+ mailbox host) | 1 | 1 (+ relay) | 1 (Atlas through AWS Marketplace) | 1 | 3–4 |
| Lock-in | lowest | lowest | low (plain containers) | highest | low–medium (Kubernetes is portable) | low–medium |
| Startup credits | none | none | Hatch | Activate (largest) | Startup programme | none of note |
| Uses the production Compose files (§0.2) | ✔ | ✔ (app machines) | only the build args (P3), + the postfix block with own Postfix | P3 | P3 | P3 |
| Who it suits | a beta or a cautious launch on minimal cash | a cost-focused team comfortable with Linux | a 1–2 person team that wants to focus on product | a funded team with credits, enterprise ambitions, or T4+ | an EU-first positioning or B2B/public-sector deals | a team set on Render's workflow |

---

## 10. Recommendation

1. **First, on any option:** record the platform decision (E-00.02). The
   Compose gaps P1–P8 (§0.2) are fixed; on A or E follow `docs/runbooks/production-host.md`.
2. **Private beta (T1): option E, one Hetzner CX43.** About $35 a month, every feature included. It's the cheapest
   and the simplest option: the production Compose stack, runbooks, backups, monitoring and own Postfix run as tested
   locally. It also proves the mail setup (PTR, DKIM, DMARC, warm-up) and the SSE edge on a real network. Add
   Coolify/Dokploy only if a UI and push-to-deploy are worth the extra Traefik hop.
3. **Public launch (T2): it depends on cash and tolerance for downtime.**
   - **Cash first:** stay on E and rescale to a CX53 (≈ $55). Add a small MongoDB secondary for a warm standby
     (≈ $95 max), and accept that a host failure costs hours.
   - **Cheapest with HA:** option A (2 app + 3 database machines, ≈ $115–150). One person must own Linux and MongoDB
     operations.
   - **Least operations work:** option B (DigitalOcean) with managed 3-node MongoDB and PITR (≈ $350–420). For a
     1–2 person team, this is the item most worth paying for. Run the SSE spike before switching, and keep the beta's
     Postfix box as the mail relay if the in-house mail policy should stay.
   - **Choose D instead of B** if EU-only providers matter for sales or the DPIA.
4. **Traction (T3) and later:** A with dedicated-core database machines (≈ $620–700) if operations stay in-house,
   or B or D. **Option C** when AWS/Atlas credits of $25k or more are granted, when enterprise customers or investors
   require AWS, or when growth heads past T3. The same images move over unchanged (with multi-arch builds); plan
   about two weeks for Terraform and a rehearsal migration (`mongodump` / Atlas Live Migration).
5. **Option F** only if the team prefers Render's workflow strongly enough to pay for three or four vendors.

Whatever the option: staging uses the same design at the smallest sizes; deploy by image tag; budget alerts at 80 %
of the **max** column; a monthly restore drill; and `make check`, `make image-scan` and `make ai-evals` green before
every release.

---

**Price sources checked** (third-party trackers where the provider's page couldn't be read; confirm in
each provider's calculator before ordering):
[Hetzner price adjustment](https://docs.hetzner.com/general/infrastructure-and-availability/price-adjustment/) ·
[Hetzner prices after the June 2026 round (trackvps)](https://trackvps.com/hetzner-price-increase) ·
[Hetzner Cloud calculator (costgoat, Dec 2026)](https://costgoat.com/pricing/hetzner) ·
[Northflank: Hetzner 2026 increases](https://northflank.com/blog/hetzner-cloud-server-price-increases) ·
[MongoDB Atlas pricing](https://www.mongodb.com/pricing) ·
[Atlas Flex costs](https://www.mongodb.com/docs/atlas/billing/atlas-flex-costs/) ·
[Render pricing](https://render.com/pricing) ·
[Render Key Value price cut](https://render.com/blog/lower-prices-for-key-value-services) ·
[OVHcloud VPS 2027 range](https://blog.ovhcloud.com/vps-2027/) ·
[netcup root servers](https://www.netcup.com/en/server/root-server) ·
[DigitalOcean MongoDB pricing](https://docs.digitalocean.com/products/databases/mongodb/details/pricing/).
