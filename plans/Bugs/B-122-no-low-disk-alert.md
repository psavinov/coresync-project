# B-122 · No alert for a nearly full disk: only the 6-hour trend alert DiskFillingUp exists

| Field | Value |
|-------|-------|
| **ID** | B-122 |
| **Type** | Bug (observability) |
| **Status** | ✅ Fixed |
| **Severity** | S2 Major |
| **Area** | Monitoring (`monitoring/alerts.yml`, `monitoring/alertmanager.yml`, `docs/observability/alerts.md`, `docs/runbooks/edge-host.md`) |
| **Found in** | Alert review (local stack: 266 volumes, 26.8 GB reclaimable; DiskFillingUp fired during rebuilds) |
| **Related tasks** | B-099, B-123, SF-033, OB-14 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Done.

## Description

The only disk-space alert is `DiskFillingUp`: `predict_linear(avail[6h], 4d) < 0` for 1 h. It catches slow growth but not a sudden jump (a deploy pulling several GB of images, a runaway log, a restore) and not a disk that sits at 98 % with a flat trend. A full disk stops MongoDB with ENOSPC (B-099) before anyone is told.

## Fix

- `monitoring/alerts.yml`: `DiskSpaceLow` (< 15 % free for 10 m, warning) and `DiskSpaceCritical` (< 5 % free for 5 m, critical → hourly mail through the critical route), same filesystem filter as `DiskFillingUp`.
- `alertmanager.yml` and `alertmanager.prod.yml.example`: `DiskSpaceCritical` inhibits `DiskSpaceLow` and `DiskFillingUp` on the same instance + mountpoint.
- `alerts.test.yml`: 10 % free → Low only; 3 % → Low + Critical; 40 % and tmpfs → nothing; nothing before `for:` elapses. A mutated threshold (0.09) makes the test fail.
- Docs: `observability/alerts.md` table, `runbooks/edge-host.md` (alert list, what to do at < 5 %), `runbooks/mongo.md`.
- `make alert-rules-test` green; rules loaded in the local Prometheus (SIGHUP), both inactive (Docker VM disk 33 % free).

## Steps to reproduce

1. Disk at 97 % used, usage flat for 6 h → no alert (trend ≥ 0).
2. Disk at 70 %, a deploy fills it in 20 minutes → no alert (needs the 6 h trend to stay negative for 1 h).

## Expected

An alert on the current free space, independent of the trend: a warning early enough to clean up, a critical one before MongoDB stops.

## Actual

Nothing fires until the predictive rule has seen an hour of decline.

## Analysis

Add threshold rules beside `DiskFillingUp` on the same filesystem filter: `DiskSpaceLow` (< 15 % free for 10 m, warning) and `DiskSpaceCritical` (< 5 % free for 5 m, critical, pages hourly through the existing `severity="critical"` route). Inhibit the warning while the critical one fires for the same mountpoint. Tests in `alerts.test.yml`; docs table and edge-host runbook updated.

## Acceptance criteria

- [x] `DiskSpaceLow` / `DiskSpaceCritical` in `monitoring/alerts.yml`, with promtool tests (fires below the threshold, silent above it).
- [x] Alertmanager inhibits `DiskSpaceLow` and `DiskFillingUp` while `DiskSpaceCritical` fires on the same mountpoint.
- [x] `docs/observability/alerts.md` and `docs/runbooks/edge-host.md` list the new alerts.
- [x] `make alerts-check` (promtool) green.
