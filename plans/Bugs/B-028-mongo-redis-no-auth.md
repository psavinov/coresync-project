# B-028 · MongoDB and Redis run without authentication or TLS on the internal network

| Field | Value |
|-------|-------|
| **ID** | B-028 |
| **Type** | Bug |
| **Status** | ✅ Fixed |
| **Severity** | S3 Minor |
| **Area** | Ops · docker compose, config |
| **Found in** | I-13.15 ASVS L2 self-assessment |
| **Related tasks** | I-13.15, I-12.03 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Found in the I-13.15 ASVS L2 self-assessment (`docs/security/asvs-l2.md`).
- Fixed (auth; TLS documented for production). Reproduced: anonymous `mongosh` and `redis-cli` read everything on both stacks.
- Compose: `mongo` gets `MONGO_INITDB_ROOT_*` (→ `--auth`) and `mongo/initdb/10-app-user.js` creates the app user `coresync` with `readWrite` on `DATABASE_NAME` only (idempotent; covers indexes + the 0015 same-db rename); `redis` runs `--requirepass` with `REDISCLI_AUTH` so in-container `redis-cli` (healthcheck, runbooks, `proxy_idle_check.sh`) signs in. `x-api-env` and the k6 / SSE-load overlays use `mongodb://coresync:…@mongo:27017/?authSource=admin` and `redis://:…@redis:6379/0`. Local defaults `local-{mongo-app,mongo-root,redis}-change-me`, overridable via `MONGO_APP_PASSWORD`, `MONGO_ROOT_PASSWORD`, `REDIS_PASSWORD`.
- Old volumes: `scripts/mongo_enable_auth.sh [e2e]` (localhost exception → root, then the same init file; second run just updates). Run on both local volumes (everyday + E2E); the everyday stack is stopped again as it was.
- `config._validate_data_stores`: outside dev mode the committed passwords are a `ConfigError`, credential-less URIs only warn (x509 allowed). `restore.sh` no longer appends `/$db` to the URI (broke with `?authSource`). Docs: `docs/local-development.md` "Data-store credentials" (host URIs, upgrade, production: private network + `tls=true` / `rediss://`), runbooks `mongo()` helper, backup-restore note, `.env.example`.
- Verified: fresh E2E volume → anonymous Mongo "requires authentication", Redis `NOAUTH`, app user refused on other dbs and admin commands; `npm run e2e` 14/14 on the upgraded volume; backup + restore with the app user; everyday stack `/health/ready` ok. Regression: `test/test_data_store_auth.py` (11). ASVS V13.2.1–3 → ✅; V12.3.1/3/4 stay 🟨 until production TLS (✅ 137 · 🟨 42 · ❌ 2).

## Description

`MONGO_URI: mongodb://mongo:27017`, Redis without `requirepass`. Anyone on the Docker network (or a compromised sidecar) can read and write everything.

## Steps to reproduce

1. `docker compose exec api` → connect to mongo/redis without credentials.

## Expected

Mongo with a least-privilege app user, Redis with ACL/password; TLS or at least a private network documented for production.

## Actual

As described.

## Analysis

Compose: `MONGO_INITDB_ROOT_*` + init script creating an app user; Redis `--requirepass` from env; update `docs/local-development.md`. ASVS V12.3.x, V13.2.1–3.
