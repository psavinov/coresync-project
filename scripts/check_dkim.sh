#!/usr/bin/env bash
# DKIM check for our own mail server (plans/11 I-11.14): builds and starts the `postfix` compose profile (Postfix +
# OpenDKIM, relaying to Mailpit), copies the test public key out of the container and runs
# backend/test/test_dkim_postfix.py: a message sent through the app's SMTP backend must arrive signed and verify.
#
#   scripts/check_dkim.sh          # everyday stack (Postfix :2525, Mailpit :8025)
#   E2E=1 scripts/check_dkim.sh    # isolated E2E stack (Postfix :12525, Mailpit :18025)
set -euo pipefail
cd "$(dirname "$0")/.."

if [ "${E2E:-}" = "1" ]; then
  compose=(docker compose -p coresync-e2e --env-file frontend/coresync/e2e/e2e.env -f docker-compose.yml --profile postfix)
  postfix_port=12525 mailpit_port=18025
else
  compose=(docker compose -f docker-compose.yml --profile postfix)
  postfix_port="${POSTFIX_PORT:-2525}" mailpit_port="${MAILPIT_PORT:-8025}"
fi
selector="${DKIM_SELECTOR:-local}"
key="$(mktemp)"
trap 'rm -f "$key"' EXIT

"${compose[@]}" up -d --build --wait mailpit postfix >/dev/null
"${compose[@]}" exec -T postfix cat "/etc/opendkim/keys/$selector.txt" > "$key"
echo "DKIM test key: $(tr -d '\n\t' < "$key" | sed 's/.*\(p=[A-Za-z0-9+/]\{16\}\).*/\1…/')"

cd backend
POSTFIX_SMTP="localhost:$postfix_port" MAILPIT_URL="http://localhost:$mailpit_port" DKIM_PUBLIC_KEY_FILE="$key" \
  DKIM_SELECTOR="$selector" .venv/bin/python -m pytest -q -p no:cacheprovider test/test_dkim_postfix.py
