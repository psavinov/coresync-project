# E-00.03 · SSE spike on the chosen platform

| Field | Value |
|-------|-------|
| **ID** | E-00.03 |
| **Type** | Technical |
| **Status** | ⬜ Not started |
| **Estimate** | 0.5 d |
| **Depends on** | E-00.02, I-08.09 |
| **Source** | [`00-overview-run-deploy.md`](../../00-overview-run-deploy.md) §5.6 #1, 08 §8.3.6 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [ ] 1. Deploy the events service to a throwaway app
- [ ] 2. Hold streams for 30+ minutes; test heartbeat, reconnect with Last-Event-ID, HTTP/2
- [ ] 3. Record limits found; tear down
- [ ] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Value

Confirms long-lived streams work (max request duration, no buffering, idle timeouts) before committing to the platform.

## Acceptance criteria

- [ ] Written result: works / workaround / blocker

