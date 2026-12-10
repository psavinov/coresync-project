#!/bin/sh
# Grafana behind the edge (OB-19, option (a) of OI-003): only when GRAFANA_HOST is set, add a TLS server for that host
# name that forwards to grafana:3000. Without it the proxy is unchanged. The file goes to /tmp (the production root
# filesystem is read-only); default.conf includes /tmp/coresync-vhosts/*.conf. Certificate: /certs/$GRAFANA_HOST.crt
# and .key from the deployment; a self-signed one is made only when none is there (local test).
#
# At the edge: Basic Authorization headers are refused (API basic auth is for bootstrap.py on the internal network),
# /metrics answers 404, /login is rate-limited per IP on top of Grafana's own lock-out, HSTS / nosniff /
# Permissions-Policy are set here for every answer (Grafana leaves them off its static files).
# GRAFANA_ALLOW_CIDRS (space-separated addresses/CIDRs, e.g. the WireGuard subnet) limits the host name to those
# sources: option (b) of OI-003 with the same TLS, cookies and SSO as option (a).
set -eu
host="${GRAFANA_HOST:-}"
[ -n "$host" ] || exit 0
case "$host" in *[!A-Za-z0-9.-]*) echo "20-grafana-vhost.sh: GRAFANA_HOST must be a host name" >&2; exit 1;; esac
access=""
for cidr in ${GRAFANA_ALLOW_CIDRS:-}; do
  case "$cidr" in *[!0-9a-fA-F.:/]*) echo "20-grafana-vhost.sh: bad entry in GRAFANA_ALLOW_CIDRS: $cidr" >&2; exit 1;; esac
  access="$access    allow $cidr;
"
done
[ -z "$access" ] || access="$access    deny all;
"

if [ ! -s "/certs/$host.crt" ] || [ ! -s "/certs/$host.key" ]; then
  openssl req -x509 -newkey rsa:2048 -nodes -days 825 -subj "/CN=$host" -addext "subjectAltName=DNS:$host" \
    -keyout "/certs/$host.key" -out "/certs/$host.crt" 2>/dev/null
  echo "20-grafana-vhost.sh: no certificate for $host, created a self-signed one (production: put the real one in /certs)"
fi

mkdir -p /tmp/coresync-vhosts
cat > /tmp/coresync-vhosts/grafana.conf <<CONF
map \$http_upgrade \$grafana_connection {
    default upgrade;
    ""      "";
}
limit_req_zone \$binary_remote_addr zone=grafana_login:1m rate=10r/m;

server {
    listen 8443 ssl;
    http2 on;
    server_name $host;
    server_tokens off;
    access_log /var/log/nginx/access.log coresync_masked;

    ssl_certificate     /certs/$host.crt;
    ssl_certificate_key /certs/$host.key;
    ssl_protocols TLSv1.2 TLSv1.3;
    client_max_body_size 1m;

    # Resolved per request, so the proxy also starts when the monitoring profile isn't running.
    resolver 127.0.0.11 valid=30s ipv6=off;
    set \$grafana_upstream http://grafana:3000;

    proxy_http_version 1.1;
    proxy_set_header Host \$host;
    proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto \$scheme;
    proxy_set_header X-Request-ID \$coresync_request_id;
    # Websocket upgrade for Grafana Live, keep-alive otherwise. Headers only here: a proxy_set_header inside a
    # location would drop all of these for that location.
    proxy_set_header Upgrade \$http_upgrade;
    proxy_set_header Connection \$grafana_connection;

    # Grafana sets these on pages and API answers but not on its static files: one set for everything, at the edge.
    proxy_hide_header Strict-Transport-Security;
    proxy_hide_header X-Content-Type-Options;
    add_header Strict-Transport-Security "max-age=31536000" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header Permissions-Policy "camera=(), microphone=(), geolocation=(), payment=(), usb=()" always;

$access
    if (\$http_authorization ~* "^basic") {
        return 403;
    }

    location = /metrics {
        return 404;
    }

    location = /login {
        limit_req zone=grafana_login burst=5 nodelay;
        limit_req_status 429;
        proxy_pass \$grafana_upstream;
    }

    location / {
        proxy_pass \$grafana_upstream;
    }
}
CONF
echo "20-grafana-vhost.sh: serving Grafana on https://$host${GRAFANA_ALLOW_CIDRS:+ for $GRAFANA_ALLOW_CIDRS only}"
