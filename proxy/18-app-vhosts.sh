#!/bin/sh
# Production host names (docs/deployment-options.md §0.2 P2). Only when APP_HOST and/or API_HOST is set (the
# production override sets both); locally nothing is written and the proxy keeps its single `localhost` server.
#
#   APP_HOST  (e.g. coresync.me)      HTTPS -> web:8080, the SPA image with its own CSP/security headers
#   API_HOST  (e.g. api.coresync.me)  HTTPS -> the API routes of api-locations.conf (/events/* unbuffered, /metrics 404)
#   :8080 (published as port 80)      /.well-known/acme-challenge/ from /var/www/acme (certbot webroot), the rest is
#                                     redirected to https
#   TLS_CERT_NAME (site)              certificate /certs/<name>.crt + .key, one certificate for both names; certbot's
#                                     deploy hook (proxy/certbot.sh) writes it there. Until then a self-signed one is
#                                     made, so nginx can start and answer the first ACME challenge.
#
# The file goes to /tmp (the production root filesystem is read-only); default.conf includes /tmp/coresync-vhosts.
set -eu
app="${APP_HOST:-}"
api="${API_HOST:-}"
[ -n "$app$api" ] || exit 0
for host in $app $api; do
  case "$host" in *[!A-Za-z0-9.-]*) echo "18-app-vhosts.sh: APP_HOST / API_HOST must be host names: $host" >&2; exit 1;; esac
done
name="${TLS_CERT_NAME:-site}"
case "$name" in *[!A-Za-z0-9._-]*) echo "18-app-vhosts.sh: bad TLS_CERT_NAME: $name" >&2; exit 1;; esac
crt="/certs/$name.crt"
key="/certs/$name.key"

if [ ! -s "$crt" ] || [ ! -s "$key" ]; then
  san=""
  for host in $app $api; do san="${san:+$san,}DNS:$host"; done
  openssl req -x509 -newkey rsa:2048 -nodes -days 30 -subj "/CN=${app:-$api}" -addext "subjectAltName=$san" \
    -keyout "$key" -out "$crt" 2>/dev/null
  echo "18-app-vhosts.sh: no certificate $crt yet, created a self-signed placeholder (issue the real one: proxy/certbot.sh)"
fi

tls="    listen 8443 ssl;
    http2 on;
    server_tokens off;
    access_log /var/log/nginx/access.log coresync_masked;
    ssl_certificate     $crt;
    ssl_certificate_key $key;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_session_cache shared:coresync_tls:5m;
    ssl_session_timeout 1h;"

mkdir -p /tmp/coresync-vhosts
{
  # The SPA first: the first TLS server is the default for unknown host names.
  if [ -n "$app" ]; then
    cat <<CONF
server {
    server_name $app;
$tls
    client_max_body_size 1m;

    # Resolved per request, so the proxy also starts before the web container does.
    resolver 127.0.0.11 valid=30s ipv6=off;
    set \$web_upstream http://web:8080;

    proxy_http_version 1.1;
    proxy_set_header Host \$host;
    proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto \$scheme;
    proxy_set_header X-Request-ID \$coresync_request_id;

    location / {
        proxy_pass \$web_upstream;
    }
}

CONF
  fi
  if [ -n "$api" ]; then
    cat <<CONF
server {
    server_name $api;
$tls
    client_max_body_size 3m;   # B-127: a 2 MB feedback screenshot is 2.8 MB as base64

    include /etc/nginx/coresync/api-locations.conf;
}

CONF
  fi
  cat <<'CONF'
# Plain HTTP (published as port 80): ACME HTTP-01 challenges for certbot, everything else to https.
server {
    listen 8080 default_server;
    server_name _;
    server_tokens off;
    access_log /var/log/nginx/access.log coresync_masked;

    location ^~ /.well-known/acme-challenge/ {
        root /var/www/acme;
        default_type text/plain;
        try_files $uri =404;
    }

    location / {
        return 301 https://$host$request_uri;
    }
}
CONF
} > /tmp/coresync-vhosts/app.conf
echo "18-app-vhosts.sh: serving${app:+ https://$app (SPA)}${api:+ https://$api (API, events)}; certificate $crt"
