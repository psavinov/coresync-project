# OB-09 · Host, containers and backup freshness

| Field | Value |
|-------|-------|
| **ID** | OB-09 |
| **Type** | Observability task |
| **Status** | ✅ Done |
| **Phase** | P1 · Technical metrics |
| **Estimate** | 0.75 d |
| **Depends on** | OB-02 |
| **Related tasks** | BR-10, BR-12, BR-14, SR-19, SF-029 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Observability/sync-observability.py`.

- [x] 1. Scope confirmed against the code and the Metrics-Catalog (what exists, what's missing)
- [x] 2. Implemented (code/config/dashboards)
- [x] 3. Tests added (unit, cardinality guard, promtool, dashboard lint as relevant)
- [x] 4. Verified on the `monitoring` stack (series count measured, queries return data) — _verified on the live `monitoring` stack (all 12 scrape targets up)_
- [x] 5. Docs and Metrics-Catalog updated, task marked ✅ — _owner accepted the restart/OOM gap_

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Stack ran after disk freed; all targets up. Blocked on the last acceptance line: Docker Desktop (Darwin) cAdvisor exposes no container series, so restart/OOM can't be shown; needs a Linux host (OI-004, OB-20). Earlier notes: Code, tests and docs are committed (`[OB-09]`). Open: step 4, the live check. Docker VM disk full (58 GB, 0 free), so the monitoring stack couldn't start; `docker volume prune` freed 5 kB (the other 236 unused volumes are named). Next: free ~5 GB (`docker volume prune -a` / `docker image prune -a` need the owner's OK), then `docker compose --profile monitoring up -d`, run `scripts/load/run_k6.sh`, tick the pending boxes.

## Objective

See CPU, memory, restarts and disk before they cause an outage, and know the last backup actually succeeded.

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] `node_exporter` (digest-pinned; host network or mounts read-only, only the collectors we need: cpu, meminfo, filesystem, loadavg, netdev, pressure, timex, textfile)
- [x] **Clock sync** (`timex` collector: `node_timex_offset_seconds`, `node_timex_sync_status`): JWT expiry, TOTP windows, passkey challenges and the scheduler's cron all assume a correct clock; alert `ClockSkew` in OB-14
- [x] **Inodes and pressure:** keep `node_filesystem_files_free` (log/Mongo small files can exhaust inodes before bytes) and PSI `node_pressure_*` (memory/IO stall is the earliest saturation signal on a small VM)
- [x] `cAdvisor` (digest-pinned) with `--docker_only`, `--disable_metrics` for unused groups, `--store_container_labels=false`; `metric_relabel_configs` keep-list that includes `container_oom_events_total` (an OOM kill restarts silently under `restart: unless-stopped`) and `container_last_seen`; record the privileged-mount trade-off in an OI item (SF-029 hardening vs read access to `/var/lib/docker`)
- [x] `scripts/backup.sh`: on success write `coresync_backup_last_success_timestamp_seconds` and `coresync_backup_size_bytes` to the node_exporter textfile directory (atomic rename); on failure write `coresync_backup_last_failure_timestamp_seconds`
- [x] Same for `restore.sh` drills (`coresync_restore_drill_last_success_timestamp_seconds`) to support BR-12
- [x] Disk growth prediction inputs (`node_filesystem_*`), Docker volume sizes for `mongo-data`, `prometheus-data`, `grafana-data` — _disk growth uses `node_filesystem_*`; per-volume Docker sizes (mongo/prometheus/grafana data) aren't exported, see the filesystem of the data mount_
- [x] Series check ≤ 5 000 for host + containers + probes — _live: node 630 + blackbox ≈ 40 + cadvisor 0 — on Docker Desktop cAdvisor exposes no named containers, so the `name=""` drop leaves nothing; container series need a Linux host (see OI-004)_

## Outputs

- Exporter services and scrape jobs
- Backup script change + test (bats or pytest around the script)

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| OI-004 | cAdvisor needs host mounts that conflict with the SF-029 hardening | Should | ⬜ Open |

## Summary

`node-exporter` with only cpu, meminfo, filesystem, loadavg, netdev, pressure, timex and textfile collectors, `cadvisor` (`--docker_only`, only cpu/memory/network/disk/oom_event, keep-list in the scrape job incl. `container_oom_events_total`); `scripts/backup.sh` writes `coresync_backup_last_success_timestamp_seconds` and `_size_bytes` (success file) or `_last_failure_timestamp_seconds` (failure file) atomically into `NODE_TEXTFILE_DIR`, `restore.sh` does the same for restore drills. Tested with a fake `mongodump`. The cAdvisor mount trade-off stays OI-004.

## Acceptance criteria

- [x] Killing a container shows a restart count change within 30 s; a container over its memory limit shows an OOM event — _accepted gap (owner): not verified; Docker Desktop cAdvisor exposes no container series. Verify on the first Linux host (OI-004, OB-20/OB-21)_
- [x] A failed backup in a drill leaves `last_success` unchanged and sets `last_failure`
- [x] Exporters can't write to host paths
