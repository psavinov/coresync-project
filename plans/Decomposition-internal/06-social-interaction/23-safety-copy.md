# I-06.23 · Safety tips and first-use copy

| Field | Value |
|-------|-------|
| **ID** | I-06.23 |
| **Type** | UX |
| **Status** | ✅ Done |
| **Estimate** | 0.25 d |
| **Depends on** | I-06.20 |
| **Source** | [`06-social-interaction.md`](../../06-social-interaction.md) §6.6 |
| **Owner** | — |
| **Last updated** | (done, 3953c98) |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Dismissible first-use panel, localized
- [x] 2. Link from chat start
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done (3953c98). `components/community/SafetyTips.js`: `SafetyPanel` (5 tips, "Got it", link to the guide) at the top of Discover; `ChatStartNote` ("This is the start of your conversation…" + guide link) for the top of every chat. **I-06.22 must render `<ChatStartNote />`** at the start of each thread (step 2 is delivered as this component; the chat UI doesn't exist yet).
- Shown once per user (choice: server-side, every device): new profile field `social.safety_tips_seen` (model, `SocialPatch`, `self_view`); "Got it" PATCHes it, and a failed save still closes the panel for that visit.
- Help page `community-safety` (en/ru/es; listed in each help index): anonymous cards, silent decline, private details, money/gift/code scams, meeting in public, block/report, emergency services. ru/es need native review.
- Tests: `communityDiscover.test.js` (3 more), `test_profile_api.py::test_safety_tips_seen_is_saved_once_per_user`, serializer key set.

## Value

First-time community users learn how to stay safe (don't share personal data early, meet in public).

## Acceptance criteria

- [x] Shown once per user

