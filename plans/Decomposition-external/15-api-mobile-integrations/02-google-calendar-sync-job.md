# E-15.02 · Google Calendar: server-side sync job

| Field | Value |
|-------|-------|
| **ID** | E-15.02 |
| **Type** | Story |
| **Status** | ⬜ Not started |
| **Estimate** | 2 d |
| **Depends on** | E-15.01, I-12.08 |
| **Source** | [`15-api-mobile-integrations.md`](../../15-api-mobile-integrations.md) §15.3 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [ ] 1. Job reacting to action changes; idempotent event mapping; error handling and backoff
- [ ] 2. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Value

Creating, editing or deleting an action updates the user's Google Calendar reliably.

## Acceptance criteria

- [ ] Edits reflected within a minute

