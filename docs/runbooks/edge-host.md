# Probes, containers and host

Alerts: `TargetDown`, `ProbeFailing`, `DiskFillingUp`, `DiskSpaceLow`, `DiskSpaceCritical`, `InodesLow`, `ContainerRestarting`, `ContainerOomKilled`, `HostMemoryHigh`, `ClockSkew`. Shorthand (`C`): [README](README.md).

- **`TargetDown` (a scrape target is gone for 2 min):** Prometheus → Status → Targets shows `lastError`. `connection refused` or timeout: the service is down, `$C ps`, `$C logs --since 10m <service>` and its own runbook. `401`: the metrics token differs, see [prometheus-production.md](../observability/prometheus-production.md).
- **Probe failing:** which `target`? `api_ready` / `proxy_ready` / `spa` → `$C ps`, `$C logs --since 10m proxy api`; `smtp` / `imap` → mail relay ([mass-bounce.md](mass-bounce.md)); `tls_cert` → [tls-cert.md](tls-cert.md).
- **Disk / inodes:** `df -h`, `df -i`, `docker system df`; prune logs (`scripts/prune_container_logs.sh`), old images (`DRY_RUN=1 scripts/prune_images.sh` to see, then without `DRY_RUN`), old backups. `DiskSpaceCritical` (< 5 % free): act now, MongoDB stops on a full disk (B-099). Unused volumes (`docker volume ls -f dangling=true`) only after checking each: they can hold data.
- **Container restarting / OOM:** `$C logs --since 30m <name>`; OOM → raise `mem_limit` in the compose override or find the leak; memory graph in *Containers and host*.
- **Host memory:** `free -m`, `docker stats --no-stream`.
- **Clock skew:** TOTP and JWT validation break. `timedatectl status`; enable NTP (`timedatectl set-ntp true`).
