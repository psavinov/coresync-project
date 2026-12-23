# SF-025 · WEBHOOK_ENCRYPTION_KEY can't be rotated without breaking webhooks; DB/Redis rotation undocumented

| Field | Value |
|-------|-------|
| **ID** | SF-025 |
| **Type** | Security finding |
| **Status** | ✅ Fixed |
| **Severity** | Low |
| **Fix now** | Yes: previous-key keyring + rewrap script + runbook rows |
| **Area** | Backend · configuration / Ops · secrets |
| **Found in** | SR-17 (code + runbook review) |
| **Reference** | ASVS V11.1.2, V13.3.4 |
| **Related tasks** | SR-17, I-15.13, I-12.20, B-028 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Fixed · ⚪ Accepted (risk accepted / false positive, with rationale below). Tick each step when it's finished and merged locally; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Confirmed (PoC / failing test / config evidence)
- [x] 2. Fix (or decision recorded for ⚪)
- [x] 3. Regression test
- [x] 4. Retested, docs/plans updated (ASVS sheet, RoPA, threat model as relevant), finding closed

### Resume notes

- **Fixed** — commit 506e1fd: `WEBHOOK_ENCRYPTION_KEY_PREVIOUS` (config + validation + local-default refusal) in the webhook keyring; `webhooks.service.rewrap_secrets` + `python -m scripts.rotate_webhook_key` (idempotent). Runbook `secret-rotation.md`: webhook-key section, rows for MONGO_APP/ROOT/ANALYTICS_PASSWORD, REDIS_PASSWORD (ACL two-password switch), UMAMI_DB_PASSWORD. Tests: `test_webhooks.py::test_rotating_the_webhook_key_keeps_deliveries_signed`, `test_config.py::test_previous_webhook_key_is_validated`. Mongo/Redis steps are documented, not drilled (drill at production setup).
- Decision (owner, REPORT.md §3): Fix.
- Code change (add `WEBHOOK_ENCRYPTION_KEY_PREVIOUS` + rewrap script, like chat) plus runbook rows.

## Description

`webhooks/service.keyring` decrypts with `[WEBHOOK_ENCRYPTION_KEY or SECRET_KEY, SECRET_KEY_PREVIOUS, SECRET_KEY]`: there is no `WEBHOOK_ENCRYPTION_KEY_PREVIOUS`, so once a dedicated webhook key is set, changing it makes every stored signing secret undecryptable. `docs/runbooks/secret-rotation.md` covers SECRET_KEY, MFA, chat and service credentials but not `WEBHOOK_ENCRYPTION_KEY`, `MONGO_*_PASSWORD`, `REDIS_PASSWORD` or the analytics/Umami/Grafana DB passwords.

## Impact

After a suspected leak the operator either can't rotate the webhook key or breaks all integrations; DB/Redis password rotation is improvised under pressure. Availability/process risk, Low.

## Steps to reproduce / evidence

`backend/src/webhooks/service.py:60-65`; runbook table "Other secrets (I-12.20)".

## Expected

Every secret has a documented, tested rotation path (SR-17 checklist).

## Analysis

Mirror the chat design: `WEBHOOK_ENCRYPTION_KEY_PREVIOUS` in `config.ENV_VARS` + validation + keyring, and a `scripts/rotate_webhook_key.py` that rewraps. Add runbook rows for Mongo (create new user password via `db.changeUserPassword`, deploy, verify) and Redis (`CONFIG SET requirepass` / ACL with two passwords during the switch).

## Acceptance criteria

- [x] Rotating `WEBHOOK_ENCRYPTION_KEY` keeps deliveries signed (test)
- [x] Runbook rows for Mongo, Redis, webhook key
