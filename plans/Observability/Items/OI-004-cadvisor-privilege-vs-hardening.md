# OI-004 · cAdvisor needs host mounts that conflict with the SF-029 hardening

| Field | Value |
|-------|-------|
| **ID** | OI-004 |
| **Type** | Observability item |
| **Status** | ✅ Done |
| **Priority** | Should |
| **Area** | Ops |
| **Found in** | OB-09 |
| **Related tasks** | OB-09, BR-04, SR-19 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Deferred (with reason). Tick each step when it's finished and merged locally; then run `python3 plans/Observability/sync-observability.py`.

- [x] 1. Gap confirmed (evidence: what's missing or failing)
- [x] 2. Done (code, config, document or decision)
- [x] 3. Verified on the monitoring stack (test, query or dashboard check)
- [x] 4. Docs/plans updated, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Gap

Container CPU/memory/restart metrics need read access to `/sys`, `/var/lib/docker` and the Docker socket or cgroups; SF-029 drops capabilities and uses read-only filesystems.

## Proposal

Options: (a) cAdvisor with read-only mounts on the ops machine only, no published port; (b) Docker daemon metrics (`metrics-addr`) plus `node_exporter` only, fewer container details; (c) skip container metrics at tier 1. Recommend (a) with a documented exception in `docs/security/`. About 0.25 d.

## Decision (only for ⚪ Deferred)

—

## Acceptance criteria

- [x] Decision recorded and the linked task updated


## Decision (SF-045)

None of options (a)–(c) as written: the Docker socket itself was the problem (root on the host, read-only mount or not). cAdvisor now reads cgroups from `/sys` and layers from `/var/lib/docker` read-only, with `cap_drop: ALL` and no host root, and gets container names from `docker-socket-proxy` (GET containers/info/version only, internal network). Container CPU, memory, OOM, restarts and fs metrics keep working; per-container network metrics are dropped (host network stays in node_exporter). Guarded by `backend/test/test_compose_docker_socket.py`. Details: Security/Findings/SF-045.
