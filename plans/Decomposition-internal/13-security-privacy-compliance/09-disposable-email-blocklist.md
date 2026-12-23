# I-13.09 · Disposable-email domain blocklist (optional)

| Field | Value |
|-------|-------|
| **ID** | I-13.09 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.25 d |
| **Depends on** | — |
| **Source** | [`13-security-privacy-compliance.md`](../../13-security-privacy-compliance.md) §13.3 Abuse |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Open blocklist file in repo; check at sign-up; update script
- [x] 2. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `backend/src/data/disposable_domains.txt` (10 455 domains from the CC0 disposable-email-domains project; upstream has no allowlist any more, so `scripts/update_disposable_domains.py` drops a local keep-list of major providers). `util/email_domains.is_disposable` (sub-domains too) rejects password sign-ups and email changes with 400 `DISPOSABLE_EMAIL` (field error on `email`); Google sign-ups aren't checked. FE text in `errors.json`. Tests `backend/test/test_disposable_email.py`.

## Value

Reduces throwaway accounts.

## Acceptance criteria

- [x] Known disposable domains rejected

