# SF-024 · Production config accepted the SECRET_KEY and S3 secret committed in docker-compose.yml

| Field | Value |
|-------|-------|
| **ID** | SF-024 |
| **Type** | Security finding |
| **Status** | ✅ Fixed |
| **Severity** | Medium |
| **Fix now** | —: closed |
| **Area** | Backend · configuration |
| **Found in** | SR-17 (config review + test) |
| **Reference** | ASVS V13.3.1, V13.2.3, CWE-798, CWE-1188 |
| **Related tasks** | SR-17, B-028, I-13.18 |
| **Owner** | Claude (review pass) |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Fixed · ⚪ Accepted (risk accepted / false positive, with rationale below). Tick each step when it's finished and merged locally; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Confirmed (PoC / failing test / config evidence)
- [x] 2. Fix (or decision recorded for ⚪)
- [x] 3. Regression test
- [x] 4. Retested, docs/plans updated (ASVS sheet, RoPA, threat model as relevant), finding closed

### Resume notes

- Fixed in 0c23540 (`[SF-024]`), tests in `test_data_store_auth.py`.

## Description

B-028 made production refuse the committed Mongo/Redis passwords, but the other committed defaults were still accepted outside dev mode: `SECRET_KEY` `local-dev-secret-key-change-me-…` (47 chars, passes the length check) and `STORAGE_SECRET_KEY` `local-s3-secret-change-me` (not validated at all).

## Impact

An operator who starts the compose file (or copies its env) with `DEV_MODE=false` and no own `SECRET_KEY` runs with a public signing key: anyone can mint access tokens for any user (and the chat/MFA/webhook key-encryption keys derive from it by default). Low likelihood, critical impact → Medium.

## Steps to reproduce / evidence

Before the fix: `load_config({'DEV_MODE': 'false', 'SECRET_KEY': 'local-dev-secret-key-change-me-0123456789abcdef'})` returned a config without error.

## Expected

Every committed local-only secret is refused outside dev mode, as B-028 does for the data stores.

## Analysis

Added `LOCAL_DEV_SECRETS` next to `LOCAL_STORE_PASSWORDS` in `config.py`; `_validate_data_stores` (non-dev only) refuses them in `SECRET_KEY`, `*_PREVIOUS`, the MFA/chat/webhook keys and `STORAGE_SECRET_KEY`. Dev mode unchanged (no new warning). A test keeps the list in step with `docker-compose.yml`.

## Acceptance criteria

- [x] Production refuses each committed value (tests)
- [x] Dev mode still starts with the compose stack (test)
