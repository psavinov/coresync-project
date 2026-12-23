# SF-027 · Base and service images are pulled by mutable tag; no automated dependency-update policy

| Field | Value |
|-------|-------|
| **ID** | SF-027 |
| **Type** | Security finding |
| **Status** | ✅ Fixed |
| **Severity** | Low |
| **Fix now** | Yes: digest pins + update-bot config in the repo |
| **Area** | Ops · supply chain / containers |
| **Found in** | SR-18 (config review; hadolint DL3018/DL3008 in SR-03) |
| **Reference** | ASVS V15.2.1, V15.1.1, SLSA L1–L2, CIS Docker 4.2 |
| **Related tasks** | SR-18, SR-19, I-12.17, SF-006 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Fixed · ⚪ Accepted (risk accepted / false positive, with rationale below). Tick each step when it's finished and merged locally; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Confirmed (PoC / failing test / config evidence)
- [x] 2. Fix (or decision recorded for ⚪)
- [x] 3. Regression test
- [x] 4. Retested, docs/plans updated (ASVS sheet, RoPA, threat model as relevant), finding closed

### Resume notes

- **Fixed** — commit 61c698f: every `FROM` and compose `image:` pinned as `tag@sha256:…`; `.github/dependabot.yml` (docker, compose, pip, npm, actions; weekly); policy and SLA (critical 7 d, high 30 d, medium 90 d) in `docs/security/dependency-updates.md`; ASVS V15.1.1 / V15.2.1 → ✅. Dependabot is dormant until a GitHub remote exists.
- Decision (owner, REPORT.md §3): Fix.
- Pin by digest + add Renovate/Dependabot config; decide the update SLA (ASVS V15.1.1 is 🟨 for the same reason).

## Description

Dockerfiles use `python:3.12-slim`, `node:24-alpine`, `nginxinc/nginx-unprivileged:1.31-alpine`, `alpine:3.22` by tag, then `apt-get upgrade`/`apk upgrade` at build. Compose services use `mongo:7`, `redis:7-alpine`, `axllent/mailpit:latest`, `postgres:17-alpine`. No Dependabot/Renovate config and no written update time frame. (Tools are pinned: Trivy, syft, oasdiff by digest.)

## Impact

Two builds of the same commit can differ; a compromised or re-pushed upstream tag enters the next build unnoticed; security updates depend on someone remembering. Low.

## Steps to reproduce / evidence

`backend/Dockerfile`, `frontend/coresync/Dockerfile`, `proxy/Dockerfile`, `mail/Dockerfile` `FROM` lines; `docker-compose.yml` `image:` lines; no `.github/dependabot.yml` / `renovate.json`.

## Expected

`FROM image:tag@sha256:…`, a bot (or a scheduled `make` target) that proposes digest/lockfile bumps, and a documented SLA (e.g. critical 7 d, high 30 d).

## Analysis

Pin digests (keeps the readable tag), keep `apk/apt upgrade` but rely on regular digest bumps; add `renovate.json` with `pinDigests` and lockfile maintenance, or Dependabot for pip/npm/docker/github-actions. SBOM per release already exists (`make image-scan`).

## Acceptance criteria

- [x] All `FROM` and compose images pinned by digest
- [x] Update policy + SLA written (closes ASVS V15.1.1)
