# I-05.18 · Enable Community: 3-step setup

| Field | Value |
|-------|-------|
| **ID** | I-05.18 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 0.75 d |
| **Depends on** | I-05.17 |
| **Source** | [`05-user-profile.md`](../../05-user-profile.md) §5.6 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Stepper; records consent; sets discoverable at the end
- [x] 2. Blocked for under-18 or unverified users with a clear message
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done:** `frontend/coresync/src/components/profile/CommunitySetup.js`: 3 steps (consent → intents + languages → server-rendered preview card via `/profile/preview`), focus moves to each step heading, "Step n of 3". **Nothing is written until "Join"**: then consent `matching_values` (source `community_setup`) + one PATCH `{intents, languages, social.discoverable: true}`. Cancel at any step writes nothing → user stays private. Under-18 / unverified → warning alert on step 1, can't continue; other unmet reasons (too new, too few values) listed and Next disabled. Entry: "Join the community" button in Settings › Social & privacy when not discoverable (`PreviewCard` now exported from SocialPrivacySettings). i18n `settings.community_setup.*` en/ru/es. Tests `src/__tests__/components/communitySetup.test.js`.

## Value

Joining the community is a short guided flow: consent → intents and languages → preview card.

## Acceptance criteria

- [x] Cancelling leaves the user private

