# SF-022 · Bounce and support mailbox reader didn't verify the IMAP server certificate

| Field | Value |
|-------|-------|
| **ID** | SF-022 |
| **Type** | Security finding |
| **Status** | ✅ Fixed |
| **Severity** | Medium |
| **Fix now** | —: closed |
| **Area** | Backend · email delivery / support inbound mail |
| **Found in** | SR-16 (manual + PoC) |
| **Reference** | ASVS V12.3.1, V12.3.2, CWE-295 |
| **Related tasks** | SR-16, SR-14, I-11.10, I-11.13 |
| **Owner** | Claude (review pass) |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Fixed · ⚪ Accepted (risk accepted / false positive, with rationale below). Tick each step when it's finished and merged locally; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Confirmed (PoC / failing test / config evidence)
- [x] 2. Fix (or decision recorded for ⚪)
- [x] 3. Regression test
- [x] 4. Retested, docs/plans updated (ASVS sheet, RoPA, threat model as relevant), finding closed

### Resume notes

- Fixed in d42105b (`[SF-022]`), regression test `test_imap_over_ssl_verifies_the_server_certificate`.

## Description

`jobs/bounces.connect` (used for both `BOUNCE_IMAP_*` and `SUPPORT_IMAP_*`) opened `imaplib.IMAP4_SSL(host, port)` without an `ssl_context`. On Python 3.12 imaplib then uses `ssl._create_stdlib_context()`, which is `_create_unverified_context`: no certificate chain check and no host-name check.

## Impact

Anyone on the network path between the worker and the mailbox host (hostile hosting network, DNS spoofing) could present any certificate, capture the mailbox password and read or inject mail: the support inbox holds users' personal data, and injected messages open support tickets. Needs network position → Medium.

## Steps to reproduce / evidence

1. `python3.12 -c "import ssl; print(ssl._create_stdlib_context is ssl._create_unverified_context)"` → `True`.
2. `inspect.getsource(imaplib.IMAP4_SSL.__init__)`: `if ssl_context is None: ssl_context = ssl._create_stdlib_context()`.
3. `backend/src/jobs/bounces.py:23` passed no context. (SMTP in `email_delivery/sender.py` already used `ssl.create_default_context()`.)

## Expected

IMAPS connections verify chain and host name like the SMTP sender does.

## Analysis

Fix: `imaplib.IMAP4_SSL(host, port, ssl_context=ssl.create_default_context())`. Plain IMAP (`*_IMAP_SSL=false`, GreenMail locally) is unchanged. Other outbound TLS checked: SMTP (default context), webhooks (`requests`, verify on), S3 (boto3, verify on).

## Acceptance criteria

- [x] `connect()` passes a context with `CERT_REQUIRED` and `check_hostname` (test)
- [x] Local GreenMail (plain IMAP) path unchanged
