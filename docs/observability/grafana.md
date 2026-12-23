# Grafana for admins: access, deployment, break-glass (OB-19)

Production Grafana runs with the `monitoring` profile of the hardened override (`docker-compose.prod.yml`). The local
stack (`docker compose --profile monitoring up -d`, http://localhost:3001) is different on purpose: anonymous Viewer
and `admin` / `${GRAFANA_ADMIN_PASSWORD:-admin}`; never expose it.

## Logging in

- Open `https://<GRAFANA_HOST>` (e.g. `grafana.coresync.me`) and choose **Sign in with Google** with the account the
  owner listed for you. An account that isn't listed is refused, even inside an allowed domain.
- You land on **Admin home**. You see the folders of your team only:

  | Team | Role | Folders |
  |------|------|---------|
  | Ops | Editor (Explore for incidents) | 00 Start here, 10 Platform, 20 Delivery, 90 Alerts |
  | Security | Editor | 00, 30 Security, 90 Alerts |
  | Product | Viewer | 00, 40 Product |
  | Owner | Admin | everything |

- Dashboards are code (`monitoring/grafana/spec`, OB-15): nothing can be saved in the UI. Explore, then put the change
  into the spec and `make dashboards`.
- Sessions end after 12 h idle or 7 days. Five wrong passwords lock the login form for 5 minutes (Grafana); the proxy
  also limits `/login` to 10 attempts a minute per IP.

**Limit to know:** folder permissions decide which dashboards a person can open, not which data they can query. Grafana
OSS has no data-source permissions, so an Editor's Explore can read any Prometheus series. All series are aggregates
without personal data (Metrics-Catalog rules, k ≥ 5 for business metrics), which is why this is accepted (threat model
N18). If a team must not see a family of metrics at all, give it its own Prometheus data source and Grafana instance.

## Requesting access

Ask the owner with your Google address and the team you need. The owner:

1. adds the address to the access file (`secrets/grafana-access.json`, same shape as
   `monitoring/grafana/access.example.json`; personal data, never in git);
2. prints the sign-in rule and puts it into the deployment's environment as `GRAFANA_ROLE_ATTRIBUTE_PATH`:
   `python3 monitoring/grafana/bootstrap.py role-path secrets/grafana-access.json`, then recreates Grafana
   (`docker compose -f docker-compose.yml -f docker-compose.prod.yml --profile monitoring up -d grafana`);
3. asks you to sign in once (that creates your Grafana user), then runs `apply` (below) to put you in your team.

Removing someone: delete the address from the file, repeat steps 2 and 3 (`apply` also removes team memberships),
and delete the user in Administration › Users.

## Deploying (owner)

1. **Exposure (OI-003).** Set `GRAFANA_HOST`; the proxy (`proxy/20-grafana-vhost.sh`) then serves that host name
   with TLS and needs `/certs/$GRAFANA_HOST.crt` and `.key` (without them it makes a self-signed pair, fine only for a
   test). Option (a), the default: a public DNS name, open to the internet, protected by SSO. Option (b) at tier 1:
   also set `GRAFANA_ALLOW_CIDRS` to the VPN subnet (or the address an SSH tunnel arrives from); every other source
   gets 403, and TLS, cookies and SSO stay the same. Port 3001 is never published in production.
2. **Secrets** (files only; Compose mounts them with their host mode and the container runs without capabilities,
   hence `chmod 644` inside a `700` directory):
   ```sh
   mkdir -m 700 -p secrets
   openssl rand -base64 24 > secrets/grafana_admin_password       # break-glass admin; also in the secret store
   openssl rand -hex 32    > secrets/grafana_secret_key
   echo unused             > secrets/grafana_google_client_secret  # until step 3
   chmod 644 secrets/grafana_*
   ```
   Other paths: `GRAFANA_ADMIN_PASSWORD_SECRET`, `GRAFANA_SECRET_KEY_SECRET`, `GRAFANA_GOOGLE_CLIENT_SECRET_SECRET`.
3. **Google sign-in.** Google Cloud console › APIs & Services › Credentials › OAuth client (Web application), redirect
   URI `https://<GRAFANA_HOST>/login/google`. Put the secret into `secrets/grafana_google_client_secret` and set
   `GRAFANA_GOOGLE_ENABLED=true`, `GRAFANA_GOOGLE_CLIENT_ID=…`, `GRAFANA_ROLE_ATTRIBUTE_PATH=…` (step 2 above) and, for
   a Google Workspace, `GRAFANA_ALLOWED_DOMAINS=coresync.me`. Once an Admin signed in with Google, set
   `GRAFANA_DISABLE_LOGIN_FORM=true`.
4. **Start** `docker compose -f docker-compose.yml -f docker-compose.prod.yml --profile monitoring --profile proxy up -d`.
   `monitoring/grafana/check-prod.sh` runs first and refuses to start with a short or default password or key, a
   secret in the environment, anonymous access or sign-up on, no `GRAFANA_HOST`, SSO on without client secret or
   role rule, or the login form off without SSO.
5. **Teams and folder permissions** (after the first start, and whenever the access file or the folders change). From
   the API image on the internal network (the proxy refuses Basic auth):
   ```sh
   docker compose -f docker-compose.yml -f docker-compose.prod.yml run --rm --no-deps -T \
     -v "$PWD/monitoring/grafana:/b:ro" -v "$PWD/secrets:/s:ro" --entrypoint python api \
     /b/bootstrap.py apply /s/grafana-access.json --host "$GRAFANA_HOST" --password-file /s/grafana_admin_password
   ```
   Add `--dry-run` to see the plan. Idempotent: a second run says "nothing to change". Members who haven't signed in
   are listed as `pending`.

## Break-glass (SSO broken)

1. On the ops host: `GRAFANA_DISABLE_LOGIN_FORM=false docker compose … up -d grafana`.
2. Sign in as `admin` with the password from the secret store (`secrets/grafana_admin_password`). The lock-out applies:
   don't guess.
3. Fix SSO, switch the login form off again, then **rotate the admin password**
   ([secret-rotation.md](../runbooks/secret-rotation.md)) and note the use in the security log.

## Backup, restore, upgrade

- `scripts/backup.sh` with `GRAFANA_VOLUME=coresync_grafana-data` also writes `coresync-grafana-<time>.archive.gz.gcm`
  (users, teams, preferences; SQLite online backup, encrypted like the database dump, pruned with it). Restore with
  Grafana stopped: `GRAFANA_VOLUME=… scripts/restore_grafana.sh <file>`. Dashboards and data sources are in git.
- Upgrades follow [dependency-updates.md](../security/dependency-updates.md#grafana-and-the-monitoring-images).

## What was checked (throwaway `ob19` stack with the prod override, Grafana 13.0.2)

| Check | Result |
|-------|--------|
| Anonymous `GET /` through the proxy | 302 to `/login`; `/api/search`, `/api/dashboards/…`, `/api/snapshots` 401; sign-up API "disabled" |
| Basic auth at the edge / `/metrics` at the edge | 403 / 404 |
| Login throttling | proxy 429 after 6 quick attempts; Grafana then refuses even the right password for 5 minutes |
| Headers | HSTS (1 year), `nosniff` and `Permissions-Policy` on every answer (set at the edge: Grafana leaves them off static files), CSP with nonce, `X-Frame-Options: deny`, no Grafana version |
| `GRAFANA_ALLOW_CIDRS` | a source outside the list gets 403; without the variable the proxy is unchanged |
| `docker inspect` | no password, key or client secret in the environment; root filesystem read-only; healthy on `/api/health` |
| Start-up guard | refuses each case listed in step 4 |
| `bootstrap.py apply` twice | teams created, members set, second run "nothing to change"; Product → 403 on folder 30, Security → 403 on 40, Ops → 403 on 30/40 |
| Backup → delete a user → restore | user and team membership back; wrong passphrase refused; `restore.sh` refuses a Grafana file |
| Upgrade 12.1.0 → 13.0.2 | existing database migrated, all 21 mounted dashboards load (prod and local anonymous stack), fresh volume + `apply` give the same permission matrix |
| ZAP baseline on the Grafana host | 0 FAIL; the missing HSTS/nosniff on static files fixed at the edge; DOMPurify / moment.js bundled in Grafana's frontend flagged (every release checked has them) → OI-012 |
| Trivy (`coresync-grafana`) | _withheld: open item_ (OI-012) |
| Google sign-in, wrong-domain account | **not run**: needs the OAuth client of step 3 (the owner sets it up on the private host). Enforced by `role_attribute_strict` + the generated rule (unit-tested) |
