#!/usr/bin/env bash
# Relay check for our own mail server (SF-028): builds the postfix image and proves who may relay through it.
#
#   scripts/check_mail_relay.sh
#
# On a throwaway Docker network (10.99.0.0/24, port published on 127.0.0.1 only):
#   1. a container on the app subnet, MAIL_MYNETWORKS="127.0.0.0/8 subnet"  -> 250 (may relay)
#   2. the same client against the image's default (loopback only)         -> 554 (refused)
#   3. this host through the published port (arrives via Docker's NAT as the gateway) -> 554 (refused)
# Nothing is delivered: the relay host is an unused address and the session ends after RCPT.
set -euo pipefail
cd "$(dirname "$0")/.."

image=coresync-postfix:relay-check net=coresync-relay-check port="${RELAY_CHECK_PORT:-12599}"
cleanup() { docker rm -f relay-subnet relay-default >/dev/null 2>&1 || true; docker network rm "$net" >/dev/null 2>&1 || true; }
trap cleanup EXIT
cleanup

docker build -q -t "$image" mail >/dev/null
docker network create --subnet 10.99.0.0/24 "$net" >/dev/null
docker run -d --name relay-subnet --network "$net" -e RELAYHOST="[10.99.0.250]:25" \
  -e MAIL_MYNETWORKS="127.0.0.0/8 subnet" -p "127.0.0.1:$port:25" "$image" >/dev/null
docker run -d --name relay-default --network "$net" -e RELAYHOST="[10.99.0.250]:25" "$image" >/dev/null
for name in relay-subnet relay-default; do
  for _ in $(seq 1 40); do
    docker exec "$name" nc -z 127.0.0.1 25 2>/dev/null && docker exec "$name" nc -z 127.0.0.1 8891 2>/dev/null && break
    sleep 0.5
  done
done

rcpt_from_subnet() {   # first RCPT reply line, sent from a container on the app network
  docker run --rm --network "$net" --entrypoint sh "$image" -c \
    "(sleep 1; echo 'EHLO app'; sleep 0.5; echo 'MAIL FROM:<no-reply@coresync.me>'; sleep 0.5;
      echo 'RCPT TO:<someone@example.org>'; sleep 0.5; echo QUIT) | nc $1 25" | grep -E '^(250 2\.1\.5|[45][0-9][0-9] )' | head -1
}
rcpt_from_host() {
  python3 -c "
import smtplib, sys
s = smtplib.SMTP('127.0.0.1', int(sys.argv[1]), timeout=10); s.ehlo('outside'); s.mail('no-reply@coresync.me')
print(s.rcpt('someone@example.org')[0]); s.quit()" "$port"
}

fail=0
check() { if [[ "$2" == "$3"* ]]; then echo "ok   $1: $2"; else echo "FAIL $1: got '$2', want $3"; fail=1; fi; }
check "app subnet may relay" "$(rcpt_from_subnet relay-subnet)" "250"
check "default image refuses the subnet" "$(rcpt_from_subnet relay-default)" "554"
check "host via published port (NAT gateway) refused" "$(rcpt_from_host)" "554"
exit $fail
