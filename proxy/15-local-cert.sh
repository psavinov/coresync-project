#!/bin/sh
# Self-signed certificate for https://localhost (I-08.19), made once and kept in the `proxy-certs` volume, so a browser
# exception (or a trusted copy, see docs/local-development.md) survives restarts. Never used outside local runs.
set -eu
if [ ! -s /certs/localhost.crt ] || [ ! -s /certs/localhost.key ]; then
  openssl req -x509 -newkey rsa:2048 -nodes -days 825 -subj "/CN=localhost" \
    -addext "subjectAltName=DNS:localhost,IP:127.0.0.1" \
    -keyout /certs/localhost.key -out /certs/localhost.crt 2>/dev/null
  echo "15-local-cert.sh: created a self-signed certificate for localhost"
fi
