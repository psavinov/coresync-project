# SR-17 · Secrets and configuration hardening

| Field | Value |
|-------|-------|
| **ID** | SR-17 |
| **Type** | Review |
| **Status** | ✅ Done |
| **Phase** | P4 · Platform & operations |
| **Estimate** | 0.5 d |
| **Depends on** | SR-03 |
| **Standards** | ASVS V13 (configuration) |
| **Related tasks** | I-13.18, B-028, plan 12 |
| **Owner** | Claude (review pass) |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Scope confirmed: code paths, routes and data listed
- [x] 2. Review checklist walked (every item ticked or marked N/A with a reason)
- [x] 3. Suspected issues verified (PoC, test or config evidence)
- [x] 4. Findings filed as `Findings/SF-NNN-*.md` and listed below
- [x] 5. Summary written, outputs saved, review marked ✅

### Resume notes

- **Update:** "open" below means at the time of this review. Now: fixed: SF-001, SF-024, SF-025.
- Done. SF-024 fixed (0c23540); SF-025 open.

## Objective

No secret is guessable, shared across environments, baked into images, or exposed by config.

## Scope

**In:**

- `.env*`, compose files, config loader, Dockerfiles, CI variables, runbooks, scripts, docs

**Out:** see README rules of engagement.

## Review checklist

- [x] Production config refuses default/dev secrets and debug → `SECRET_KEY` required ≥ 32 chars; encryption keys length-checked; `FLASK_DEBUG` only with `DEV_MODE`, debugger refused on non-loopback (`main.py`); `METRICS_TOKEN` required; CORS `*` refused; B-028 store passwords refused. **The compose `SECRET_KEY` and S3 secret were accepted → SF-024 (fixed: `LOCAL_DEV_SECRETS`)**
- [x] Secrets not in images/logs/errors/bundle → `.dockerignore` excludes `.env*` in both contexts; runtime SPA image holds only the build (public `REACT_APP_*`); redaction filter masks bearer/JWT/`password=`/emails in every log line and exception; error tracking scrubs (SR-07/SR-08); local log sample (8.8k lines from api/events/worker/scheduler) had 0 emails and 0 JWTs (raw user ids in gunicorn's access log = SF-001)
- [x] Separate secrets per environment; rotation → each environment sets its own via the secret store (deployment-options C17); `secret-rotation.md` covers SECRET_KEY, MFA, chat, SMTP/IMAP, storage, metrics, Grafana, backup, Facebook. **Gaps: WEBHOOK_ENCRYPTION_KEY (no `_PREVIOUS`), Mongo/Redis passwords → SF-025**. Rotation tested: `test_secret_rotation.py`, chat rewrap tests
- [x] Git history scan (SR-03) → 0 leaks
- [x] Debug/admin toggles → `API_DOCS` defaults to dev mode only; dev email controller dev-only; Werkzeug debugger guarded; JSON errors carry no stack traces outside dev (SR-08)
- [x] File permissions → backups written with umask 077; DKIM key chmod 0600; deployment docs: env files 0600 on hosts (option A), platform secret stores (B–D). Host-level check deferred to the real host (SR-24)

## Method & tools

gitleaks, `docker history`, config tests

## Outputs

- Secret inventory: [`inventory/secret-inventory.md`](inventory/secret-inventory.md)
- Findings filed: SF-024 (fixed), SF-025

## Findings

| ID | Finding | Severity | Status |
|----|---------|----------|--------|
| [SF-024](Findings/SF-024-committed-compose-secrets-accepted-in-prod.md) | Production accepted the SECRET_KEY / S3 secret committed in docker-compose.yml | Medium | ✅ Fixed |
| [SF-025](Findings/SF-025-secret-rotation-gaps.md) | WEBHOOK_ENCRYPTION_KEY not rotatable; DB/Redis rotation undocumented | Low | ⬜ Open |

## Summary

**Covered:** config loader validation, compose defaults, `.dockerignore`, SPA build args, log redaction (with a local
log sample), rotation runbook vs. every secret in `config.ENV_VARS`, gitleaks result.

**Solid:** fail-closed production config (secret length, leaked values, debug, CORS, metrics token, store passwords),
redaction filter on every handler, no secret in images or the bundle.

**Fixed inline:** SF-024 (committed compose SECRET_KEY / S3 secret refused outside dev; dev unchanged).

**Open:** SF-025. `docker history` on production images and host file permissions are checked in SR-24 on the real
target.

## Acceptance criteria

- [x] Every checklist item is ticked or N/A with a reason
- [x] Every confirmed issue has an SF file; no finding lives only in notes
- [x] Outputs saved and linked above
