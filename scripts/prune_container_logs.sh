#!/usr/bin/env bash
# SF-033: keeps container logs within the 30 days stated in docs/privacy/retention.md. docker-compose.prod.yml rotates
# json-file logs by size (10 MB x 5 per container); this removes rotated files older than LOG_RETENTION_DAYS (default 30).
# Run daily from the host's cron/systemd timer as root (needs /var/lib/docker/containers). The live file is at most
# 10 MB; DRY_RUN=1 only lists.
set -euo pipefail
days="${LOG_RETENTION_DAYS:-30}"
dir="${DOCKER_CONTAINERS_DIR:-/var/lib/docker/containers}"
if [ "${DRY_RUN:-0}" = 1 ]; then
  find "$dir" -name '*-json.log.[0-9]*' -type f -mtime "+$days" -print
else
  find "$dir" -name '*-json.log.[0-9]*' -type f -mtime "+$days" -print -delete
fi
