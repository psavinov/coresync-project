# Reverse proxy (plans/11 I-08.19): HTTPS with HTTP/2, `/events/*` to the events service without buffering, the rest to
# the API. Locally https://localhost:8443; in production (APP_HOST / API_HOST) also the SPA host, HTTP on 8080 for ACME
# and the redirect, and periodic reloads for renewed certificates (18-app-vhosts.sh, 40-reload-certs.sh).
# Same nginx base as the SPA image (frontend/coresync/Dockerfile); openssl only to make the local certificate.
FROM nginxinc/nginx-unprivileged:1.31-alpine@sha256:b5047b9b76845eac124358373c6852377c52e4b05834a47647e955dd91cb8f1e
USER root
RUN apk upgrade --no-cache && apk add --no-cache openssl && mkdir -p /certs /var/www/acme && chown 101:101 /certs
COPY 15-local-cert.sh /docker-entrypoint.d/15-local-cert.sh
COPY 18-app-vhosts.sh /docker-entrypoint.d/18-app-vhosts.sh
COPY 20-grafana-vhost.sh /docker-entrypoint.d/20-grafana-vhost.sh
COPY 40-reload-certs.sh /docker-entrypoint.d/40-reload-certs.sh
COPY api-locations.conf /etc/nginx/coresync/api-locations.conf
COPY default.conf /etc/nginx/conf.d/default.conf
RUN chmod 0755 /docker-entrypoint.d/15-local-cert.sh /docker-entrypoint.d/18-app-vhosts.sh \
      /docker-entrypoint.d/20-grafana-vhost.sh /docker-entrypoint.d/40-reload-certs.sh
USER 101
EXPOSE 8080 8443
