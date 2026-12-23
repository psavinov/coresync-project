# E-12.15 · External uptime checks and alerting

| Field | Value |
|-------|-------|
| **ID** | E-12.15 |
| **Type** | Technical |
| **Status** | ⬜ Not started |
| **Estimate** | 0.5 d |
| **Depends on** | E-12.09 |
| **Source** | [`12-platform-operations.md`](../../12-platform-operations.md) §12.6 SLOs |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [ ] 1. Uptime Kuma on a separate small host (or probe job in a second region)
- [ ] 2. Alerts to email/phone; on-call rota and escalation documented
- [ ] 3. SLO alerts (availability 99.5 %, p95 < 300 ms, reminder delivery < 60 s)
- [ ] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Value

Founders are paged when the app is down or slow.

## Acceptance criteria

- [ ] Test outage triggers an alert

