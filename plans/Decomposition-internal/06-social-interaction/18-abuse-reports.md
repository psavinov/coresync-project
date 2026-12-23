# I-06.18 · Report abuse, auto-hide, auto-suspend

| Field | Value |
|-------|-------|
| **ID** | I-06.18 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-06.01 |
| **Source** | [`06-social-interaction.md`](../../06-social-interaction.md) §6.6 Reporting |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `POST /social/reports` from card, invite or chat
- [x] 2. Auto-hide reported user from the reporter
- [x] 3. After N independent reports → suspend social features
- [x] 4. Tests
- [x] 5. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done:** `backend/src/social/reports.py` (`file_report`, `independent_reporters`, `suspend`, `reported_either_way`) and `social/controller.py` (first social blueprint): `POST /social/reports {target_ref, context, reason, note?, ref_id?}` (signed in, 20/hour, never feature-gated; `target_ref` = a card's candidate ref or a user ref; bad/foreign/expired refs → 404 like an unknown person; a repeat while open returns the open report, 200). Auto-hide: `social.rules` reason REPORTED hides the pair from each other **both ways** (no retaliation invites). Auto-suspend: **3** distinct reporters within **30 days** who are themselves social-eligible (so throwaway accounts don't count) → `users.social_suspended_until = 9999-12-31` + `social_suspension {at, reason}`, match-candidate rows purged both ways; eligibility then fails with SOCIAL_SUSPENDED, so every rules check fails. Threshold: `SOCIAL_AUTO_SUSPEND_REPORTS` (default 3). **Choices (tunable):** N = 3, window 30 days, dismissed reports don't count, hide is two-way. Lifting a suspension and reviewing reports are the moderation admin task. Tests `backend/test/test_social_reports.py`.

## Value

One tap reports a person; repeated reports suspend them pending review.

## Acceptance criteria

- [x] Suspended users vanish from matching

