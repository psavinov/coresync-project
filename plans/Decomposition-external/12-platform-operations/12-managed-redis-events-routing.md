# E-12.12 · Managed Redis and `/events/*` routing in production

| Field | Value |
|-------|-------|
| **ID** | E-12.12 |
| **Type** | Technical |
| **Status** | ⬜ Not started |
| **Estimate** | 0.75 d |
| **Depends on** | E-12.07, E-00.03 |
| **Source** | [`08-notifications-sse.md`](../../08-notifications-sse.md) §8.3.6, §8.8 phase 6 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [ ] 1. Managed Redis/Valkey
- [ ] 2. LB routes `/events/*` to the events service; buffering off; idle timeout ≥ 60 s; HTTP/2 at the edge
- [ ] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Value

Real-time notifications work in production across instances.

## Acceptance criteria

- [ ] Stream stays open 30 min on staging

