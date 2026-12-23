# I-11.14 · Postfix + OpenDKIM container (local config)

| Field | Value |
|-------|-------|
| **ID** | I-11.14 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-12.03 |
| **Source** | [`11-email-push-delivery.md`](../../11-email-push-delivery.md) §11.3 Sending |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Dockerfile/config for Postfix + OpenDKIM with a test key
- [x] 2. Compose profile relaying to Mailpit; verify DKIM signature in tests
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `mail/` (Alpine 3.22, Postfix 3.10.15 + OpenDKIM 2.11): `entrypoint.sh` fills `main.cf` / `opendkim.conf` from env (`MAIL_DOMAIN`, `MAIL_HOSTNAME`, `DKIM_SELECTOR`, `RELAYHOST`, `SMTP_TLS_LEVEL`, `MAIL_MYNETWORKS`), generates a 2048-bit test key on first start if none is mounted (never committed; volume `dkim-keys`), starts OpenDKIM (inet 8891, relaxed/relaxed rsa-sha256, signs From…List-Unsubscribe(-Post), oversigns From) and `postfix start-fg`. No open relay (`permit_mynetworks, reject`), `milter_default_action = tempfail` (never sends unsigned), `always_add_missing_headers = yes` (Date/Message-ID, then signed). Gotcha: OpenDKIM signs only for `InternalHosts` (default 127.0.0.1), set to the same ranges as `mynetworks`.
- Compose profile `postfix` (SMTP :2525, relays to Mailpit). The app uses it with `APP_SMTP_HOST=postfix APP_SMTP_PORT=25` (compose now reads those, default Mailpit). `scripts/check_dkim.sh` (`E2E=1` for the E2E stack, :12525) copies the public record out and runs the dkimpy verification (new dev dependency `dkimpy==1.1.8`; `make lock` fails with pip 26 + pip-tools 7.4.1, so the lock was compiled from a scratch venv with pip < 25.1 — worth bumping pip-tools).
- Production (E-11): mount the real key at `/etc/opendkim/keys/<selector>.private`, empty `RELAYHOST`, `MAIL_HOSTNAME` = PTR name, DNS TXT from `<selector>.txt`; VERP return-path still comes from the app (I-11.10).

## Value

Our own mail server image is built and tested locally (DKIM signing verified), ready to deploy.

## Scope

**Out (other tasks):**

- Public DNS, PTR, IP warm-up (E-11)

## Acceptance criteria

- [x] Signed test email verifies with the test public key (`scripts/check_dkim.sh` → `backend/test/test_dkim_postfix.py`; a tampered copy fails)

