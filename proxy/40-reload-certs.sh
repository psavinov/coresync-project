#!/bin/sh
# Production only (APP_HOST / API_HOST set): reload nginx every PROXY_RELOAD_HOURS (default 12) so a certificate that
# certbot renewed into /certs (proxy/certbot.sh) is picked up without a restart. A reload keeps open SSE streams on the
# old workers until they end. The loop runs in the background; nginx (PID 1 after the entrypoint) reaps it.
set -eu
[ -n "${APP_HOST:-}${API_HOST:-}" ] || exit 0
hours="${PROXY_RELOAD_HOURS:-12}"
case "$hours" in ''|*[!0-9]*|0) echo "40-reload-certs.sh: PROXY_RELOAD_HOURS must be a whole number of hours" >&2; exit 1;; esac
(
  while sleep $((hours * 3600)); do
    nginx -s reload
  done
) </dev/null >/dev/null 2>&1 &
echo "40-reload-certs.sh: reloading nginx every ${hours} h for renewed certificates"
