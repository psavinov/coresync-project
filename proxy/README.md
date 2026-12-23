# Reverse proxy

The nginx in front of the app: HTTPS with HTTP/2, the live stream without buffering, everything else to the API.

| File | Contents |
|------|----------|
| [`default.conf`](default.conf) | The local server, https://localhost:8443 |
| [`api-locations.conf`](api-locations.conf) | API routes, shared by local and production |
| [`15-local-cert.sh`](15-local-cert.sh) | Creates a self-signed certificate once |
| [`18-app-vhosts.sh`](18-app-vhosts.sh) | Production host names (`APP_HOST`, `API_HOST`) and the redirect to HTTPS |
| [`20-grafana-vhost.sh`](20-grafana-vhost.sh) | Optional host name for Grafana |
| [`40-reload-certs.sh`](40-reload-certs.sh), [`certbot.sh`](certbot.sh) | Let's Encrypt certificates and their renewal |

Start it with `docker compose --profile proxy up -d`. Access logs leave out ids and secrets from addresses. Production setup:
[edge host](../docs/runbooks/edge-host.md); certificate problems: [runbook](../docs/runbooks/tls-cert.md).
