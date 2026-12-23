# Our own outgoing mail server (plans/11 I-11.14, plans/11 §11.3 Sending): Postfix + OpenDKIM on Alpine.
# Locally (`docker compose --profile postfix up -d postfix`) it signs every message with a DKIM test key made on first
# start and relays to Mailpit; in production RELAYHOST is empty (direct delivery) and the real key is mounted at
# /etc/opendkim/keys/<selector>.private (DNS, PTR and IP warm-up are E-11, out of scope here).
FROM alpine:3.25@sha256:deacde40308b959536d03736c06b3d40e090189155a25fe244ec5c606cf9dc2e
RUN apk upgrade --no-cache && apk add --no-cache postfix opendkim opendkim-utils ca-certificates \
    && mkdir -p /etc/opendkim/keys /run/opendkim && chown -R opendkim:opendkim /etc/opendkim /run/opendkim
COPY main.cf /etc/postfix/main.cf.in
COPY opendkim.conf /etc/opendkim/opendkim.conf
COPY entrypoint.sh /usr/local/bin/entrypoint.sh
RUN chmod 0755 /usr/local/bin/entrypoint.sh
EXPOSE 25
HEALTHCHECK --interval=10s --timeout=3s --start-period=10s CMD postfix status >/dev/null 2>&1 && nc -z 127.0.0.1 8891
ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
