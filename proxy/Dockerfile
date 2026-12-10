# Local reverse proxy (plans/11 I-08.19): reproduces the production edge in front of api + events:
# HTTPS with HTTP/2, `/events/*` to the events service without buffering, the rest to the API.
# Same nginx base as the SPA image (frontend/coresync/Dockerfile); openssl only to make the local certificate.
FROM nginxinc/nginx-unprivileged:1.31-alpine@sha256:b5047b9b76845eac124358373c6852377c52e4b05834a47647e955dd91cb8f1e
USER root
RUN apk upgrade --no-cache && apk add --no-cache openssl && mkdir -p /certs && chown 101:101 /certs
COPY 15-local-cert.sh /docker-entrypoint.d/15-local-cert.sh
COPY 20-grafana-vhost.sh /docker-entrypoint.d/20-grafana-vhost.sh
COPY default.conf /etc/nginx/conf.d/default.conf
RUN chmod 0755 /docker-entrypoint.d/15-local-cert.sh /docker-entrypoint.d/20-grafana-vhost.sh
USER 101
EXPOSE 8443
