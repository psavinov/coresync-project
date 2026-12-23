# E-15.01 · Google Calendar: OAuth connect (offline access)

| Field | Value |
|-------|-------|
| **ID** | E-15.01 |
| **Type** | Story |
| **Status** | ⬜ Not started |
| **Estimate** | 1.5 d |
| **Depends on** | E-00.05, I-15.01 |
| **Source** | [`15-api-mobile-integrations.md`](../../15-api-mobile-integrations.md) §15.3 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [ ] 1. OAuth with offline scope; `calendar_links` with encrypted refresh token
- [ ] 2. Connect/disconnect in Settings
- [ ] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Value

Users connect Google Calendar once; the connection no longer expires after an hour.

## Acceptance criteria

- [ ] Token refresh works after 1 h

