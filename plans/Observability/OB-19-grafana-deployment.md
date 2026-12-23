# OB-19 · Grafana deployment: local and production, access control

| Field | Value |
|-------|-------|
| **ID** | OB-19 |
| **Type** | Observability task |
| **Status** | ✅ Done |
| **Phase** | P4 · Dashboards and Grafana |
| **Estimate** | 1.5 d |
| **Depends on** | OB-15 |
| **Related tasks** | SR-04, SR-17, SR-19, BR-10, BR-14, docs/deployment-options.md C14, SF-029 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Observability/sync-observability.py`.

- [x] 1. Scope confirmed against the code and the Metrics-Catalog (what exists, what's missing)
- [x] 2. Implemented (code/config/dashboards)
- [x] 3. Tests added (unit, cardinality guard, promtool, dashboard lint as relevant)
- [x] 4. Verified on the `monitoring` stack (series count measured, queries return data)
- [x] 5. Docs and Metrics-Catalog updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Implemented and committed (`[OB-19]` fdb028c). Everything in the checklist is built and was verified on a throwaway `ob19` stack with the prod override (`docs/observability/grafana.md` "What was checked"). **Open, owner's part:** (1) OI-003: pick option (a) public host + SSO or (b) + `GRAFANA_ALLOW_CIDRS`; provide DNS name + certificate, a Google OAuth client, admin e-mails per team. Then test Google sign-in and "wrong-domain account refused" (acceptance 1, second half) and switch `GRAFANA_DISABLE_LOGIN_FORM=true`. (2) OI-012: decide on the 1 Critical / 38 High left inside the upstream Grafana 13.0.2 binary (acceptance 4); adding `.trivyignore` entries was deliberately left to the owner. Step 5 stays open until both are closed.
- Owner decided both: private host (OI-003 ✅; host, certificate, OAuth client set up by the owner), findings accepted (OI-012 ✅, `.trivyignore`). Task closed; the live Google sign-in check runs when the owner configures the OAuth client.

## Objective

Admins reach Grafana securely in production; locally it stays one command away.

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] Compose: keep `--profile monitoring` as the switch; add Grafana, Prometheus, Alertmanager and exporters to `docker-compose.prod.yml` with the SF-029 hardening (read-only rootfs + tmpfs, `cap_drop: [ALL]`, `no-new-privileges`, limits, log rotation, internal network, healthchecks), digest-pinned images, Dependabot entries — _`docker-compose.prod.yml`: prometheus, alertmanager (own volume; the base `depends_on: mailpit` reset, which made the prod monitoring config invalid), grafana, exporters, cAdvisor; no published ports; Grafana image `monitoring/grafana/image` (13.0.2 by digest + `apk upgrade`) in Dependabot's docker directories. Prometheus scrape auth/retention/Alertmanager prod config stay OB-20_
- [x] Exposure decision with the owner (record as OI item, default **proxy + SSO**): (a) own host name behind the existing proxy with TLS, (b) VPN/SSH tunnel only at tier 1. Never publish port 3001 on the public interface in production — _both built, switched by `GRAFANA_HOST` (proxy vhost `proxy/20-grafana-vhost.sh`) and `GRAFANA_ALLOW_CIDRS`; decision itself: OI-003 (owner)_
- [x] Authentication: anonymous off, sign-up off, org creation off, `disable_login_form` once OAuth works (keep a break-glass admin password in the secret store, rotated per `secret-rotation.md`); Google OAuth restricted by `allowed_domains`/e-mail list, `role_attribute_path` mapping to Viewer/Editor, owner = Admin; `cookie_secure`, `cookie_samesite=lax`, `strict_transport_security`, `content_security_policy`, no gravatar, no analytics/news/update checks, no plugin install, no external snapshots, no public dashboards — _`monitoring/grafana/grafana.prod.ini`; e-mail list via `role_attribute_strict` + `bootstrap.py role-path` (owner = Admin, Ops/Security = Editor for Explore, Product = Viewer); login form switch `GRAFANA_DISABLE_LOGIN_FORM`; live Google test waits for the OAuth client (OI-003)_
- [x] Secrets from files only (`GF_SECURITY_ADMIN_PASSWORD__FILE`, OAuth client secret, `GF_SECURITY_SECRET_KEY`); nothing in compose env or git; local defaults remain obviously insecure and are refused outside DEV (startup check, like `config.py` does for `METRICS_TOKEN`) — _`$__file{}` in the ini + compose secrets; `check-prod.sh` entrypoint refuses short/default secrets, secrets in env, anonymous, sign-up, missing domain, SSO half-configured, login form off without SSO (each case run)_
- [x] Authorization: teams Ops / Security / Product, folder permissions from Dashboards.md, applied by an idempotent `monitoring/grafana/bootstrap.py` (Grafana HTTP API) because permission provisioning is Enterprise-only; test the script against a throwaway Grafana — _done on 12.1 (migrated) and 13.0.2 (fresh volume): second run "nothing to change"; unit tests with a fake API_
- [x] Provisioning: datasources and dashboards read-only from git; version pinned; upgrade procedure in the update policy (SF-027 time frames) — _`docs/security/dependency-updates.md#grafana-and-the-monitoring-images`_
- [x] Backup: `grafana-data` (SQLite: users, teams, preferences) added to `scripts/backup.sh`; restore tested; dashboards need no backup (git) — _`GRAFANA_VOLUME` in `scripts/backup.sh` (SQLite online backup, same encryption and pruning), `scripts/restore_grafana.sh` (stdin only, integrity check, refuses while running); user deleted → restored; `restore.sh` refuses Grafana files_
- [x] Resources: limits (≈ 256 MB), health check on `/api/health`; audit: Grafana server log kept 30 days with the container log pruning — _256 MB, `/api/health` healthcheck, `router_logging`, json-file rotation_
- [x] Local: anonymous Viewer stays **only** under `DEV_MODE`; local admin password still defaulted but printed once in the README — _base compose (dev) only; `docs/local-development.md`, `monitoring/grafana/README.md`; a test keeps it out of prod_
- [x] Security check: scan the image (Trivy via `scripts/image-scan.sh`), ZAP baseline on the Grafana URL, verify login rate limiting, header set, no `/metrics` exposure to the internet — _ZAP baseline 0 FAIL (edge headers fixed); lock-out + proxy 429 verified; `/metrics` 404 at the edge; Trivy: 12.1.0 → 13.0.2, remaining binary findings → OI-012_

## Outputs

- Compose/prod override changes, Grafana config (`grafana.ini` via env or file), bootstrap script
- OI item recording the exposure decision
- Short admin guide: how to log in, request access, break-glass

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| OI-003 | Exposure option and SSO inputs (DNS, certificate, OAuth client, e-mails) | Must | ✅ Done (private host) |
| OI-012 | Grafana binary: 1 Critical / 38 High with no upstream fix | Must | ✅ Done (accepted) |

## Summary

Production Grafana is built and verified; the owner chose a private host and accepted the upstream binary findings until review. Hardened prod service (no port, read-only, no capabilities, 256 MB, health check), `grafana.prod.ini` (no anonymous/sign-up/snapshots/public dashboards/plugins/gravatar/telemetry, secure cookies, HSTS, CSP, lock-out, Google SSO with strict per-address roles), secrets only as files with a start-up guard, proxy host with optional CIDR allow-list, Basic auth refused and `/metrics` hidden at the edge, `bootstrap.py` for teams and folder permissions, Grafana SQLite backup/restore, image 13.0.2 + Alpine fixes. Admin guide `docs/observability/grafana.md`; threat model N18; rotation rows; upgrade procedure. Commit `[OB-19]`.

## Acceptance criteria

- [x] In the prod-override stack: anonymous request → login redirect; wrong-domain Google account refused — _first half verified (302 → /login, API 401); Google half enforced by config and unit-tested, live check when the owner sets up the OAuth client_
- [x] A Product-team user can't open folder 30; a Security user can't open folder 40
- [x] No secret in `docker inspect` env or git; `docker compose config` clean
- [x] Image scan has no unresolved High/Critical — _remaining upstream-binary findings accepted by the owner (OI-012, `.trivyignore`); scan exits 0_
