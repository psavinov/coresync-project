# Runbooks

Written steps for the on-call person (plans/12 §12.6, I-12.20). Commands are for the Docker Compose stack; in
production run the same commands against its compose project / hosts. Every procedure marked "tested" was run
end to end on the isolated E2E stack (`-p coresync-e2e`). Reviewed and signed off by the owners.

| Runbook | When | Tested locally |
|---------|------|----------------|
| [Production on one host](production-host.md) | first production deploy with the Compose files (options A/E): settings, certificates, mail, checks | ✔ (isolated project, all profiles) |
| [Deploy and roll back](deploy-rollback.md) | every release; a release misbehaves | ✔ (deploy by tag, roll back by tag) |
| [Backup and restore](backup-restore.md) | nightly backups; data loss or corruption | ✔ (I-12.14) |
| [Rotate secrets](secret-rotation.md) | yearly; staff change; a secret leaked | ✔ `SECRET_KEY` dual-key (I-13.18 tests) |
| [Job / webhook backlog](job-backlog.md) | queue depth grows, jobs fail, emails late | ✔ (queue depth, pause email, drain) |
| [Support tickets](support-tickets.md) | working the support queue: list, assign, reply, audit | ✔ (reply arrived in Mailpit) |
| [Mass email bounce](mass-bounce.md) | many users suddenly `undeliverable` | ✔ (pause, find by code, clear) |
| [Grant or revoke admin](../security/rbac.md#first-admin-manual-only) | first admin; staff change; lost admin access | unit tests only (I-07.11) |
| [Security incident / data breach](security-incident.md) + [breach register](breach-register.md) | suspected breach, account or staff takeover, leaked secret (AEPD 72 h, user notice, Art. 33(5) record) | paper tabletop (SF-032); contacts to fill by the owner |
| [Mongo index failure](index-failure.md) | "Missing index" warnings, slow queries, failed migration | ✔ (drop, detect, recreate) |
| [API health and SSE](api-health.md) | saturation, worker timeouts, exceptions, SLO burn | alert-driven (OB-14) |
| [MongoDB](mongo.md) | Mongo down, pool wait, replication lag, exporter down | alert-driven (OB-14) |
| [Redis](redis.md) | Redis down or full, limiter failing open | alert-driven (OB-14) |
| [TLS certificate](tls-cert.md) | certificate expires in < 14 days | alert-driven (OB-14) |
| [AI cost and fallbacks](ai-cost.md) | AI spend or fallback alerts | alert-driven (OB-14) |
| [Probes, containers, host](edge-host.md) | probe, disk, OOM, restart, clock alerts | alert-driven (OB-14) |
| [Prometheus and Alertmanager](../observability/prometheus-production.md) | monitoring itself: token 401, Alertmanager down or mails failing, rule failures, TSDB disk | alert-driven + live token/size-cap checks (OB-20) |
| [Failed privacy request](privacy-requests.md) | export or erasure failed | alert-driven (OB-14) |
| [Moderation backlog](moderation.md) | abuse reports waiting | alert-driven (OB-14) |

Shared shorthand used in the runbooks:

```sh
C="docker compose"                                    # E2E stack: docker compose -p coresync-e2e --env-file frontend/coresync/e2e/e2e.env
                                                      # production host: production-host.md (both compose files + profiles)
APP="api events worker scheduler"                     # everything that runs the coresync-api image
# Mongo and Redis need credentials (B-028); both come from the containers' own environment.
mongo() { $C exec -T -e Q="$1" mongo sh -c 'mongosh --quiet -u "$MONGO_INITDB_ROOT_USERNAME" -p "$MONGO_INITDB_ROOT_PASSWORD" --authenticationDatabase admin "${DATABASE_NAME:-coresync}" --eval "$Q"'; }
redis() { $C exec -T redis redis-cli "$@"; }                  # signs in with REDISCLI_AUTH
```

Health: `GET /health/live` (process up) and `GET /health/ready` (Mongo, Redis, migrations). Metrics,
dashboards and alerts: `docker compose --profile monitoring up -d`, Grafana http://localhost:3001; what runs where:
[observability/README.md](../observability/README.md).
