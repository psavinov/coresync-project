# SF-028 · Postfix relays and DKIM-signs for every private address range without SMTP AUTH

| Field | Value |
|-------|-------|
| **ID** | SF-028 |
| **Type** | Security finding |
| **Status** | ✅ Fixed |
| **Severity** | Medium |
| **Fix now** | Yes: narrow mynetworks default + loopback port bind; per-deployment subnet set at rollout |
| **Area** | Ops · mail server |
| **Found in** | SR-19 (config review) |
| **Reference** | CWE-284, CWE-923, ASVS V13.2 |
| **Related tasks** | SR-19, I-11.14, SF-012 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Fixed · ⚪ Accepted (risk accepted / false positive, with rationale below). Tick each step when it's finished and merged locally; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Confirmed (PoC / failing test / config evidence)
- [x] 2. Fix (or decision recorded for ⚪)
- [x] 3. Regression test
- [x] 4. Retested, docs/plans updated (ASVS sheet, RoPA, threat model as relevant), finding closed

### Resume notes

- **Fixed** — commit d78520a: `mail/entrypoint.sh` default `MAIL_MYNETWORKS=127.0.0.0/8`; keyword `subnet` expands to the container's own network(s); the Docker gateway is always excluded first (`!gw/32`, first-match in Postfix mynetworks and OpenDKIM InternalHosts) unless `MAIL_TRUST_GATEWAY=1`. Compose: `127.0.0.0/8 subnet` + trust gateway (laptop) with the port bound to 127.0.0.1. New `scripts/check_mail_relay.sh` (app subnet 250; default image 554; host through the published port = NAT gateway 554). `scripts/check_dkim.sh` still passes. Docs: deployment-options C10 rows per option (corrected the false 'SMTP AUTH + TLS' claim → WireGuard + MAIL_MYNETWORKS), local-development. SASL not added (no remote clients needed in any option); at rollout set MAIL_MYNETWORKS to the app hosts.
- Decision (owner, REPORT.md §3): Fix at production setup.
- Config change in `mail/` (narrow MAIL_MYNETWORKS default, optional SASL); needs a mail test (scripts/check_dkim.sh) afterwards.

## Description

`mail/entrypoint.sh` defaults `MAIL_MYNETWORKS` to `127.0.0.0/8 10.0.0.0/8 172.16.0.0/12 192.168.0.0/16`; `main.cf` has `inet_interfaces = all`, `smtpd_relay_restrictions = permit_mynetworks, reject` and no SASL; OpenDKIM signs for the same ranges (`InternalHosts`).

## Impact

Any host or container on the private network (Hetzner 10.0.0.0/16, a cloud VPC, any other compose service) can send mail as `@coresync.me` with a valid DKIM signature: one compromised container becomes a signed-phishing source and burns the domain's reputation. Where the published port is NAT'd through a Docker gateway (userland proxy, Docker Desktop), external clients also appear as 172.x and the server is an open signing relay. Deployment option B even describes reaching this image "with SMTP AUTH + TLS", which it doesn't support. Medium.

## Steps to reproduce / evidence

`mail/entrypoint.sh` (`MAIL_MYNETWORKS` default), `mail/main.cf` (`mynetworks`, `smtpd_relay_restrictions`, no `smtpd_sasl_*`), `mail/opendkim.conf` (`InternalHosts`); `docker-compose.yml` publishes `2525:25` on all interfaces.

## Expected

Only the app's own hosts/containers may relay (explicit CIDR or a dedicated Docker network), or SMTP AUTH over TLS is required; port 25 not published inbound.

## Analysis

Default `MAIL_MYNETWORKS` to loopback only and require operators to set the app subnet; add optional SASL (Dovecot SASL or `cyrus-sasl` with a single credential) + `smtpd_tls_security_level=encrypt` for remote clients; bind the compose port to 127.0.0.1 (with SF-012). Document in `docs/deployment-options.md` C10.

## Acceptance criteria

- [x] A client outside the configured app subnet gets `Relay access denied` (test)
- [x] Deployment docs list the exact relay setting per option
