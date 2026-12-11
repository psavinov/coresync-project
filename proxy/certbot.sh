#!/bin/sh
# Let's Encrypt for the production proxy (docs/deployment-options.md §0.2 P2), run by the `certbot` service of
# docker-compose.prod.yml (certbot image, HTTP-01 through the proxy's port 80 webroot /var/www/acme).
#
#   $C run --rm certbot issue    first certificate for APP_HOST + API_HOST (+ CERTBOT_EXTRA_DOMAINS, e.g. a public
#                                GRAFANA_HOST), then `$C exec proxy nginx -s reload`
#   (service default)            renewal loop: `certbot renew` twice a day; the proxy reloads every 12 h
#
# Settings: CERTBOT_EMAIL (expiry notices; empty = none), CERTBOT_STAGING=1 (Let's Encrypt staging, for a dry run),
# TLS_CERT_NAME (site). The deploy hook copies the certificate to /certs/<TLS_CERT_NAME>.crt|.key and to
# /certs/<domain>.crt|.key for every name on it (so 20-grafana-vhost.sh finds its host), readable by the proxy's user 101.
set -eu
name="${TLS_CERT_NAME:-site}"

deploy_hook() {   # certbot sets RENEWED_LINEAGE and RENEWED_DOMAINS
  umask 077
  for target in "$name" $RENEWED_DOMAINS; do
    cp -L "$RENEWED_LINEAGE/fullchain.pem" "/certs/$target.crt.new"
    cp -L "$RENEWED_LINEAGE/privkey.pem" "/certs/$target.key.new"
    chown 101:101 "/certs/$target.crt.new" "/certs/$target.key.new"
    chmod 0644 "/certs/$target.crt.new"
    mv -f "/certs/$target.crt.new" "/certs/$target.crt"
    mv -f "/certs/$target.key.new" "/certs/$target.key"
  done
  echo "certbot.sh: installed the certificate for $RENEWED_DOMAINS in /certs (the proxy picks it up at its next reload)"
}

case "${1:-renew-loop}" in
  deploy-hook)
    deploy_hook
    ;;
  issue)
    domains=""
    for d in ${APP_HOST:-} ${API_HOST:-} ${CERTBOT_EXTRA_DOMAINS:-}; do domains="$domains -d $d"; done
    [ -n "$domains" ] || { echo "certbot.sh: set APP_HOST / API_HOST" >&2; exit 1; }
    if [ -n "${CERTBOT_EMAIL:-}" ]; then contact="--email $CERTBOT_EMAIL"; else contact="--register-unsafely-without-email"; fi
    staging=""
    [ "${CERTBOT_STAGING:-0}" != "1" ] || staging="--test-cert"
    # shellcheck disable=SC2086
    certbot certonly --non-interactive --agree-tos $contact $staging --webroot -w /var/www/acme \
      --cert-name "$name" --key-type ecdsa $domains \
      --deploy-hook "/bin/sh /usr/local/bin/coresync-certbot deploy-hook"
    ;;
  renew-loop)
    trap 'exit 0' TERM INT
    while :; do
      certbot renew --non-interactive --quiet --webroot -w /var/www/acme || echo "certbot.sh: renewal failed, retrying in 12 h" >&2
      sleep 43200 &
      wait $!
    done
    ;;
  *)
    echo "usage: certbot.sh [issue | renew-loop | deploy-hook]" >&2
    exit 2
    ;;
esac
