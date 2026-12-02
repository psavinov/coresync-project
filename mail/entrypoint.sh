#!/bin/sh
# Postfix + OpenDKIM in one container (I-11.14). Settings (env):
#   MAIL_DOMAIN (coresync.me)          signing domain and myorigin
#   MAIL_HOSTNAME (mail.$MAIL_DOMAIN)  HELO name; must match the sending IP's PTR in production
#   DKIM_SELECTOR (local)              DNS: <selector>._domainkey.<domain> TXT = keys/<selector>.txt
#   RELAYHOST ("")                     e.g. [mailpit]:1025 locally; empty = deliver directly (production)
#   SMTP_TLS_LEVEL (may)               outgoing TLS: may | encrypt | none
#   MAIL_MYNETWORKS                    who may send through it (default: loopback + private ranges)
# A missing key is generated (2048-bit RSA) into /etc/opendkim/keys: that's the local test key. Never commit one.
set -eu
export MAIL_DOMAIN="${MAIL_DOMAIN:-coresync.me}"
export MAIL_HOSTNAME="${MAIL_HOSTNAME:-mail.$MAIL_DOMAIN}"
export DKIM_SELECTOR="${DKIM_SELECTOR:-local}"
export RELAYHOST="${RELAYHOST:-}"
export SMTP_TLS_LEVEL="${SMTP_TLS_LEVEL:-may}"
export MAIL_MYNETWORKS="${MAIL_MYNETWORKS:-127.0.0.0/8 10.0.0.0/8 172.16.0.0/12 192.168.0.0/16}"
MAIL_INTERNAL_HOSTS="$(echo "$MAIL_MYNETWORKS" | tr -s ' ' ',')"   # the same clients are signed for

fill() { # envsubst for the few ${VAR}s we use, leaving Postfix's own $vars alone
  sed -e "s|\${MAIL_DOMAIN}|$MAIL_DOMAIN|g" -e "s|\${MAIL_HOSTNAME}|$MAIL_HOSTNAME|g" \
      -e "s|\${DKIM_SELECTOR}|$DKIM_SELECTOR|g" -e "s|\${RELAYHOST}|$RELAYHOST|g" \
      -e "s|\${SMTP_TLS_LEVEL}|$SMTP_TLS_LEVEL|g" -e "s|\${MAIL_MYNETWORKS}|$MAIL_MYNETWORKS|g" \
      -e "s|\${MAIL_INTERNAL_HOSTS}|$MAIL_INTERNAL_HOSTS|g" "$1"
}
fill /etc/postfix/main.cf.in > /etc/postfix/main.cf
fill /etc/opendkim/opendkim.conf > /etc/opendkim/opendkim.run.conf

key="/etc/opendkim/keys/$DKIM_SELECTOR.private"
if [ ! -s "$key" ]; then
  opendkim-genkey -b 2048 -d "$MAIL_DOMAIN" -s "$DKIM_SELECTOR" -D /etc/opendkim/keys
  echo "entrypoint: generated a DKIM test key; public record in keys/$DKIM_SELECTOR.txt"
fi
chown -R opendkim:opendkim /etc/opendkim/keys
chmod 0600 "$key"

newaliases
opendkim -x /etc/opendkim/opendkim.run.conf
echo "entrypoint: OpenDKIM signing for d=$MAIL_DOMAIN s=$DKIM_SELECTOR; relayhost=${RELAYHOST:-direct}"
exec postfix start-fg
