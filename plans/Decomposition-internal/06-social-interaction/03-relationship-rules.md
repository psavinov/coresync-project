# I-06.03 · Relationship rules service (blocks, contacts, cooldowns)

| Field | Value |
|-------|-------|
| **ID** | I-06.03 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-06.01 |
| **Source** | [`06-social-interaction.md`](../../06-social-interaction.md) §6.2 Hard filters, §6.8 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `can_see`, `can_invite`, `can_message` with all hard filters
- [x] 2. Property-based test (Hypothesis) on random block/contact graphs
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done:** `backend/src/social/rules.py`: pure `see_decision` / `invite_decision` / `message_decision` over `UserFacts` + `PairFacts`, DB wrappers `can_see` / `can_invite` / `can_message` (+ `load_user`, `load_pair`, `blocked_either_way`). Returns `Decision(allowed, reason)`; order SELF, BLOCKED (always wins), NOT_ELIGIBLE (social.eligibility), NOT_DISCOVERABLE, ALREADY_CONTACTS, INVITE_PENDING, COOLDOWN, NO_SHARED_LANGUAGE, INVITES_CLOSED; messaging = not blocked + sender not suspended + active contact. **Choices:** `invites_from` also hides people from suggestions (no point suggesting someone you can't invite); "same_country" needs both countries set and equal; reasons are for logs/tests only, API callers answer 404 so blocks stay undetectable. Hypothesis==6.170.28 added to dev deps (dev lock regenerated; `.hypothesis/` ignored). Tests `backend/test/test_social_rules.py`: per-filter cases, 300 random graphs on the pure rules, 25 random graphs through mongomock loaders.

## Value

One place decides whether two people may see, invite or message each other, so block guarantees can't be bypassed.

## Acceptance criteria

- [x] Blocked pairs never pass any check, in either direction

