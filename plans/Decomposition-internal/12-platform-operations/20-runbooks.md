# I-12.20 · Runbooks

| Field | Value |
|-------|-------|
| **ID** | I-12.20 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-12.14 |
| **Source** | [`12-platform-operations.md`](../../12-platform-operations.md) §12.6 Runbooks |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `infra/runbooks/`: deploy/rollback, restore, rotate secrets, webhook backlog, mass bounce, index failure
- [x] 2. Each tested locally where possible
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Runbooks live in **`docs/runbooks/`** (not `infra/runbooks/`: backup-restore and secret-rotation were already there). Index `README.md` + `deploy-rollback.md`, `job-backlog.md` (covers the Stripe webhook backlog once webhooks exist: they'll be jobs), `mass-bounce.md`, `index-failure.md`; `secret-rotation.md` gained an "Other secrets" table; `backup-restore.md` unchanged (I-12.14).
- Supporting changes: compose images are now `coresync-api:${IMAGE_TAG:-latest}` / `coresync-web:…` (deploy/rollback by tag; image-scan and load overlays follow); `python -m db.check_indexes [--fix]` (exit 1 when missing; test `test_check_indexes.py`).
- Tested on the E2E stack: deploy by tag → healthy, rollback to the previous tag → healthy; queue depth + pausing the email queue (3 emails held, then delivered); requeue of a synthetic dead letter; mass-bounce aggregate + targeted `$unset`; dropped `action_logs.uniq_action_occurrence` → detected → recreated.
- **Open:** review by the second founder (acceptance criterion) — then mark ✅.
- (batch 9): both founders signed off the runbooks (`docs/runbooks/README.md` notes it). Closed.

## Value

Anyone on call can deploy, roll back, restore or rotate secrets by following written steps.

## Acceptance criteria

- [x] Runbooks reviewed by the second founder

