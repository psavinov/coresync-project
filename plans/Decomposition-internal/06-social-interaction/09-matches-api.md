# I-06.09 · Discover API: anonymous match cards

| Field | Value |
|-------|-------|
| **ID** | I-06.09 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 0.75 d |
| **Depends on** | I-06.08, I-06.02, I-06.07 |
| **Source** | [`06-social-interaction.md`](../../06-social-interaction.md) §6.4 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `GET /social/matches?cursor=` (paged, daily page cap) and `POST …/{ref}/dismiss` (30-day cooldown)
- [x] 2. Anonymous projection only
- [x] 3. Tests: no handle/name leak
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done:** `backend/src/social/discover.py`: `GET /social/matches?cursor=` (10 per page, best first; opaque cursor = score + alias key) and `POST /social/matches/<card_id>/dismiss` (30-day `dismissed` cooldown, never shortens a longer one; rows purged both ways; 204). Gate: `social.enabled` + eligible (403 with reasons) + discoverable (403 NOT_DISCOVERABLE). **Daily page cap by role:** new limit feature `social.match_pages_per_day` (free 3, advanced 5, premium 10; every page request counts; 403 LIMIT_REACHED), seed re-run in migration **0048_match_pages_feature**. Card = `anonymous_card` (visibility flags + k-anonymity) + `card_id` (opaque candidate ref) + per-viewer alias rendered in the viewer's language + `why {badge, parts}`; **choice:** shared values / goal areas appear in "why" only if the candidate shows them. `labels.values` gives localized titles. Rows re-checked with bulk rules on read; stale ones hidden and purged. Tests `backend/test/test_social_discover.py` (no id/handle/name/email in responses).

## Value

Users see anonymous, explained suggestions of people like them.

## Acceptance criteria

- [x] Response never contains raw ids or names

