# Crypto inventory (SR-16)

| What | Algorithm / library | Key / material | Key location | Rotation |
|---|---|---|---|---|
| Passwords | bcrypt (cost default 12) over `sha256$` HMAC pre-hash (B-023); legacy bcrypt still verified | per-hash salt | in hash | rehash on login |
| Access / MFA-step JWTs | HS256 (PyJWT), `algorithms=[…]` pinned, `iss`/`aud` checked, `kid` header | `SECRET_KEY` (+ `SECRET_KEY_PREVIOUS`) | env / secret store | `docs/runbooks/secret-rotation.md` |
| Refresh sessions | random token (`secrets`), stored as hash | — | Mongo `sessions` (hash only) | per session |
| TOTP secrets | Fernet / MultiFernet (AES-128-CBC + HMAC-SHA256) | `MFA_ENCRYPTION_KEY` (default: from `SECRET_KEY`) + `_PREVIOUS` | env | runbook §MFA |
| Recovery codes | bcrypt (cost 10); sets created earlier: salted SHA-256 | per-hash salt | Mongo (hash only) | regenerate |
| Chat messages + previews | envelope: AES-256-GCM per-value data key, wrapped by AES-256-GCM KEK (`util/field_crypto.py`), AAD = record id, random 96-bit nonces | `CHAT_ENCRYPTION_KEY` (default: from `SECRET_KEY`) + `_PREVIOUS` | env (not in DB) | `scripts/rotate_chat_key.py` (rewrap only) |
| Spam fingerprints | HMAC-SHA256 (chat keyring) | derived from chat key | env | with chat key |
| Webhook signing secrets (at rest) | same envelope `Keyring("webhooks")` | `WEBHOOK_ENCRYPTION_KEY` (default `SECRET_KEY`), + `_PREVIOUS` (SF-025) | env | runbook, `scripts.rotate_webhook_key` |
| Webhook payload signatures | HMAC-SHA256 | per-endpoint `whsec_` + `secrets.token_urlsafe(32)` | Mongo (sealed) | regenerate per endpoint |
| Email-link tokens (verify, reset, email change) | `secrets` random, only SHA-256 stored, single use, TTL | — | Mongo `email_tokens` (hash) | per token |
| Unsubscribe / avatar & storage URLs, VERP, ALTCHA | itsdangerous `URLSafeSerializer` / HMAC-SHA256 | `SECRET_KEY` | env | with `SECRET_KEY` |
| Log / consent IP / error user hashes | HMAC-SHA256 truncated | `SECRET_KEY` | env | changes with key (documented) |
| Analytics pseudonyms | salted hash, salt rotated (`ANALYTICS_SALT_ROTATION_DAYS`) | rotating salt | Mongo | automatic |
| Backups | AES-256-GCM in authenticated chunks, key by PBKDF2-SHA256 with 600,000 rounds (`scripts/backup_tool.py`, SF-023) | `BACKUP_PASSPHRASE` | secret store | runbook |
| DKIM | RSA-2048, rsa-sha256 | `/etc/opendkim/keys/<selector>.private` (0600, volume) | mail host | new selector |
| TLS edge (local proxy) | TLS 1.2/1.3, nginx default ciphers, self-signed | `proxy-certs` volume | — | production: platform/Let's Encrypt |
| Outbound TLS | SMTP `ssl.create_default_context()`; IMAP now verified (**SF-022**, fixed); requests/boto3 verify on | system CA | — | — |
| Randomness | `secrets` / `os.urandom` / `AESGCM.generate_key` for every token and key; `random` only for public handles, A/B stats seed, eval fixtures, load test; frontend `Math.random` only for request/tab ids, quotes, backoff jitter | — | — | — |
