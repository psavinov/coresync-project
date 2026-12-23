# Operations scripts

Run them from the root of the repository. Each explains its settings at the top of the file.

| Script | What it does |
|--------|--------------|
| [`backup.sh`](backup.sh), [`restore.sh`](restore.sh) | Encrypted database backup and restore |
| [`restore_grafana.sh`](restore_grafana.sh) | Restore Grafana's users and settings |
| [`prune_images.sh`](prune_images.sh), [`prune_container_logs.sh`](prune_container_logs.sh) | Keep the server's disk free and logs within their retention time |
| [`mongo_enable_auth.sh`](mongo_enable_auth.sh) | Turn on logins for an old local database |
| [`smoke_api.py`](smoke_api.py) | Quick test of a running API with a throwaway user |
| [`image-scan.sh`](image-scan.sh) | Known vulnerabilities and contents of our images |
| [`zap-scan.sh`](zap-scan.sh) | Security scan of the local stack (`make zap`) |
| [`check_dkim.sh`](check_dkim.sh), [`check_mail_relay.sh`](check_mail_relay.sh) | Tests of the [`mail/`](../mail/README.md) server |
| [`proxy_idle_check.sh`](proxy_idle_check.sh) | A live connection stays open through the [`proxy/`](../proxy/README.md) |
| [`licence_report.py`](licence_report.py) | Licences of what we ship (`make licences`) |
| [`textfile_metrics.sh`](textfile_metrics.sh) | Helper: reports backups to Prometheus |

| Folder | Contents |
|--------|----------|
| [`load/`](load/README.md) | Load tests |
| [`security/`](security/README.md) | The ASVS self-assessment |
| [`zap/`](zap/README.md) | Settings of the security scan |

Before restoring anything, read the [backup runbook](../docs/runbooks/backup-restore.md). Commands inside the app are in
[`backend/src/scripts/`](../backend/src/scripts/README.md).
