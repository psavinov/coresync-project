#!/bin/sh
# Production start-up guard for Grafana (OB-19), the counterpart of config.py's checks for METRICS_TOKEN/SECRET_KEY:
# refuses to start with the local defaults, missing or short secrets, anonymous access, or a login-form switch that
# would lock everyone out. Runs as the container entrypoint in docker-compose.prod.yml, then hands over to /run.sh.
set -eu
fail() { echo "check-prod.sh: $*; refusing to start (docs/observability/grafana.md)" >&2; exit 1; }
size() { [ -r "$1" ] && tr -d '\r\n' < "$1" | wc -c | tr -d ' ' || echo 0; }
is_true() { case "$(echo "${1:-}" | tr '[:upper:]' '[:lower:]')" in true|1|yes|on) return 0;; esac; return 1; }

admin=/run/secrets/grafana_admin_password
key=/run/secrets/grafana_secret_key
google=/run/secrets/grafana_google_client_secret

[ "$(size "$admin")" -ge 16 ] || fail "the admin password secret is missing or shorter than 16 characters"
case "$(tr -d '\r\n' < "$admin")" in admin|admin123|password|changeme|local-*) fail "the admin password is a known default";; esac
[ "$(size "$key")" -ge 32 ] || fail "the secret key is missing or shorter than 32 characters"
[ "$(tr -d '\r\n' < "$key")" != "SW2YcwTIb9zpOOhoPsMm" ] || fail "the secret key is Grafana's public default"
[ -r "$google" ] || fail "the Google client secret file must exist (any placeholder while SSO is off)"
[ -n "${GRAFANA_DOMAIN:-}" ] || fail "GRAFANA_DOMAIN is not set"
! is_true "${GF_AUTH_ANONYMOUS_ENABLED:-false}" || fail "anonymous access is on"
! is_true "${GF_USERS_ALLOW_SIGN_UP:-false}" || fail "sign-up is on"
for name in GF_SECURITY_ADMIN_PASSWORD GF_SECURITY_SECRET_KEY GF_AUTH_GOOGLE_CLIENT_SECRET; do
  eval "value=\${$name:-}"
  [ -z "$value" ] || fail "$name is set in the environment (secrets come from files only)"
done
if is_true "${GF_AUTH_GOOGLE_ENABLED:-false}"; then
  [ -n "${GRAFANA_GOOGLE_CLIENT_ID:-}" ] || fail "Google sign-in is on but GRAFANA_GOOGLE_CLIENT_ID is empty"
  [ "$(size "$google")" -ge 16 ] || fail "Google sign-in is on but the client secret is a placeholder"
  [ -n "${GRAFANA_ROLE_ATTRIBUTE_PATH:-}" ] || fail "Google sign-in is on but GRAFANA_ROLE_ATTRIBUTE_PATH is empty (nobody could sign in)"
elif is_true "${GF_AUTH_DISABLE_LOGIN_FORM:-false}"; then
  fail "the login form is off but Google sign-in isn't on: nobody could sign in"
fi
exec /run.sh "$@"
