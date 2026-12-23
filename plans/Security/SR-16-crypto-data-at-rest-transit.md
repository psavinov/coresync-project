# SR-16 · Cryptography, data at rest and in transit

| Field | Value |
|-------|-------|
| **ID** | SR-16 |
| **Type** | Review |
| **Status** | ✅ Done |
| **Phase** | P4 · Platform & operations |
| **Estimate** | 0.5 d |
| **Depends on** | SR-01 |
| **Standards** | ASVS V11 (cryptography), V12 (secure communication), V14 (data protection) |
| **Related tasks** | I-13.18, I-13.19, B-028 |
| **Owner** | Claude (review pass) |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Scope confirmed: code paths, routes and data listed
- [x] 2. Review checklist walked (every item ticked or marked N/A with a reason)
- [x] 3. Suspected issues verified (PoC, test or config evidence)
- [x] 4. Findings filed as `Findings/SF-NNN-*.md` and listed below
- [x] 5. Summary written, outputs saved, review marked ✅

### Resume notes

- **Update:** "open" below means at the time of this review. Now: fixed: SF-022, SF-023.
- Done. SF-022 fixed (d42105b); SF-023 open. Live testssl.sh against a real edge left for SR-24 (no production edge yet).

## Objective

Strong, current cryptography wherever it matters, and no plaintext path for sensitive data.

## Scope

**In:**

- TLS (edge and internal), Mongo/Redis auth+TLS, backups, field encryption, key management, random generation, hashing

**Out:** see README rules of engagement.

## Review checklist

- [x] TLS at the edge → local `proxy/default.conf`: `ssl_protocols TLSv1.2 TLSv1.3`, nginx default ciphers, HTTP/2, `server_tokens off`; self-signed, so OCSP stapling N/A locally. HSTS `max-age=31536000; includeSubDomains` from the API (`util/security_headers.py`, HTTPS + non-dev only) and the SPA (`src/security/headers.js`); no `preload` (decide at launch, needs every subdomain on HTTPS). Production edge is per deployment option (LB/ACM/Let's Encrypt): **testssl.sh run deferred to SR-24** against the real edge
- [x] Internal → Mongo/Redis auth on in compose (B-028), committed passwords refused outside dev (`_validate_data_stores`); TLS to stores is per option (`tls=true` / `rediss://` in the URI; deployment-options C8/C9 say TLS off-host / private VPC). Outbound: SMTP verifies (`create_default_context`); **IMAPS didn't verify certificates → SF-022 (fixed)**; requests/boto3 verify by default
- [x] Backups → `scripts/backup.sh`: umask 077, PBKDF2 (200k) + AES-256-CBC, passphrase from env, checksum file; deletion ledger re-applies erasures after restore and its 400-day TTL bounds backup life (`backup-restore.md`), restore drill recorded there. **No MAC, password in argv → SF-023**. Off-site copy/immutability is per option (C13)
- [x] Field-level encryption (chat) → envelope AES-256-GCM, fresh 256-bit data key + 96-bit `os.urandom` nonce per value, AAD binds the record id, KEK from env (not in Mongo), `kid` per key, `_PREVIOUS` keys + rewrap script; TOTP secrets Fernet with MultiFernet rotation. Default KEKs derive from `SECRET_KEY` (SHA-256 with a purpose label): acceptable, dedicated keys recommended in the runbook
- [x] Randomness → every token/key from `secrets`/`os.urandom`/`AESGCM.generate_key`; Bandit B311 hits are public handles, A/B stats seed, eval fixtures, load test. Frontend `Math.random` only for request/tab ids, quote picks and SSE backoff jitter; no security token is made in the browser
- [x] No home-grown crypto → `cryptography` (AESGCM, Fernet), PyJWT with pinned `algorithms`, bcrypt, itsdangerous, stdlib `hmac`; the TOTP implementation (`auth/totp.py`) is RFC 6238 over stdlib HMAC (tested against RFC vectors in I-13.04). pip-audit clean (SR-03)
- [x] Disk encryption → N/A in code: host/volume encryption is a provider setting per option (Hetzner volumes are not encrypted by default; managed DBs in B/C encrypt at rest). Noted for SR-25 risk register; chat, MFA and webhook secrets are encrypted at the field level regardless

## Method & tools

testssl.sh, grep, config review

## Outputs

- Crypto inventory: [`inventory/crypto-inventory.md`](inventory/crypto-inventory.md)
- Findings filed: SF-022 (fixed), SF-023

## Findings

| ID | Finding | Severity | Status |
|----|---------|----------|--------|
| [SF-022](Findings/SF-022-imap-ssl-no-certificate-check.md) | IMAP mailbox reader didn't verify the server certificate | Medium | ✅ Fixed |
| [SF-023](Findings/SF-023-backup-encryption-unauthenticated-uri-in-argv.md) | Backups: unauthenticated AES-CBC, Mongo password in argv | Low | ⬜ Open |

## Summary

**Covered:** password hashing, JWTs, session/email tokens, TOTP and chat field encryption, webhook secret sealing,
HMAC uses, randomness (backend + SPA), outbound TLS clients, local edge TLS/HSTS, backup encryption.

**Solid:** chat envelope encryption (per-value keys, AAD, key ids, rewrap rotation); every token from `secrets`;
only hashes of refresh and email-link tokens stored; JWT algorithms pinned; no custom primitives.

**Fixed inline:** SF-022 (IMAPS certificate and host-name check).

**Open / uncertain:** SF-023; HSTS preload and disk encryption are launch/hosting decisions; testssl.sh against the
real edge is left for SR-24.

## Acceptance criteria

- [x] Every checklist item is ticked or N/A with a reason
- [x] Every confirmed issue has an SF file; no finding lives only in notes
- [x] Outputs saved and linked above
