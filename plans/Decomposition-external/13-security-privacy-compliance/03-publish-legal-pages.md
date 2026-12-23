# E-13.03 · Publish legal pages and wire consent versions

| Field | Value |
|-------|-------|
| **ID** | E-13.03 |
| **Type** | Task |
| **Status** | 🟨 In progress |
| **Estimate** | 0.5 d |
| **Depends on** | E-13.01, E-13.02, I-13.10 |
| **Source** | [`13-security-privacy-compliance.md`](../../13-security-privacy-compliance.md) §13.1 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Pages in the SPA; versions set in config; sign-up checkbox links
- [ ] 2. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Pages, versions and the re-consent prompt are in the app (SF-039, I-13.10). Left: check on staging that a new version asks for consent again.

## Value

Legal texts are live, linked from sign-up and footer, and acceptance is versioned.

## Acceptance criteria

- [ ] Version bump triggers re-consent on staging

