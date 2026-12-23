# SF-045 · cAdvisor runs in production with the Docker socket, the host root filesystem and default capabilities

| Field | Value |
|-------|-------|
| **ID** | SF-045 |
| **Type** | Security finding |
| **Status** | ✅ Fixed |
| **Severity** | Low |
| **Fix now** | Yes: compose change in the repo (decision between the options is the owner's) |
| **Area** | Ops · containers / monitoring |
| **Found in** | Follow-up review (manual code and config review of `main` at 2a9ca34) |
| **Reference** | CIS Docker Benchmark 5.4, 5.25, 5.31; ASVS V13.4; CWE-250 |
| **Related tasks** | SR-19, SF-029, OI-004 (Observability) |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Fixed · ⚪ Accepted (risk accepted / false positive, with rationale below). Tick each step when it's finished and merged locally; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Confirmed (PoC / failing test / config evidence)
- [x] 2. Fix (or decision recorded for ⚪)
- [x] 3. Regression test
- [x] 4. Retested, docs/plans updated (ASVS sheet, RoPA, threat model as relevant), finding closed

### Resume notes

- Found by config review. OI-004 (Observability, open) records the metric trade-off but not that the socket gives host root.
- Fixed in `2c8c671`. cAdvisor has no Docker socket, no `/` or `/var/run` mount and `cap_drop: ALL`; it asks Docker for container names through `docker-socket-proxy` (tecnativa v0.5.0, pinned digest; only GET containers/info/version, POST off; read-only socket, internal `docker-api` network, cap_drop ALL). Verified on Docker Desktop: CPU, memory, OOM, start time and fs metrics still carry container names; container create/exec/images through the proxy answer 403; the proxy is unreachable from the default network. Per-container network metrics are off (needed the host /proc; no dashboard or alert used them) and dropped from both keep-lists. `test_compose_docker_socket.py` fails if any other service mounts the socket. OI-004 closed with this decision. Not run on the production host.

## Description

`docker-compose.yml:401-413` (profile `monitoring`): cAdvisor mounts `/:/rootfs:ro`, `/var/run:/var/run:ro` (this includes `/var/run/docker.sock`), `/sys:/sys:ro` and `/var/lib/docker:ro`. `docker-compose.prod.yml:337-341` adds only log rotation and limits and keeps the default capabilities and root user. A read-only bind mount doesn't make a Unix socket read-only: anything that can run code in this container can call the Docker API (start a privileged container, mount the host), which is root on the host. It also reads every file on the host through `/rootfs` (including `./secrets/*` and `secrets/app.env`).

## Impact

cAdvisor serves an unauthenticated HTTP API on the `default` compose network, where every app container can reach it. A vulnerability in cAdvisor, or a compromised image (it is pinned by digest), turns into full host compromise: all secrets, the database, backups. The rest of the production stack was hardened so that no single container has this power (SF-029). Needs a second flaw to exploit: low likelihood × critical impact: Low.

## Steps to reproduce / evidence

1. `docker compose -f docker-compose.yml -f docker-compose.prod.yml --profile monitoring config | grep -A12 'cadvisor:'` → the four host mounts, no `cap_drop`, no `user`.
2. In the running container: `ls -l /var/run/docker.sock` → present and connectable.

## Expected

No container holds the Docker socket or the whole host filesystem in production, or the one that does is isolated and the exception is written down in `docs/security/`.

## Analysis

Options: (a) drop `/var/run` and run cAdvisor on cgroups only (`--docker_only=false`, container names from cgroup paths; fewer labels); (b) a socket proxy that allows only `GET /containers/json` and `/containers/*/json` (e.g. a pinned docker-socket-proxy on its own internal network); (c) no cAdvisor at tier 1: node_exporter cgroup metrics and Docker's own `metrics-addr`. In every case: `cap_drop: [ALL]` plus only what it needs, its own internal network shared with Prometheus only, and `/rootfs` narrowed to what the enabled collectors read. Same review for `node-exporter` (`/:/host:ro`, already `cap_drop: ALL`): limit the mount or accept with a note. Close OI-004 with the decision.

## Acceptance criteria

- [x] `docker compose … config` shows no Docker socket in any production service (or only behind a read-only API proxy), checked by a test in `make check`
- [x] Container dashboards and alerts still work (or are removed with the decision recorded); OI-004 closed
