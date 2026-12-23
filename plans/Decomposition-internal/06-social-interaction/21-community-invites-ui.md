# I-06.21 · Community UI: Invites

| Field | Value |
|-------|-------|
| **ID** | I-06.21 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-06.12, I-06.20 |
| **Source** | [`06-social-interaction.md`](../../06-social-interaction.md) §6.7 |
| **Owner** | — |
| **Last updated** | (done, 39a2a93) |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Tabs Received/Sent, anonymous cards, Accept/Decline/Block
- [x] 2. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done (39a2a93). `components/community/Community.js` = sub-nav (Discover `/app/community`, Invites `/app/community/invites`, real links with aria-current) inside `CanvasRoute community`; `Invites.js` = WAI-ARIA tabs Received/Sent (arrow/Home/End).
- Received: sender's anonymous card (shared `CardDetails` from Discover.js), preset text + quoted note; Accept (toast with revealed name/handle; LIMIT_REACHED → UpgradePrompt in the card), Decline (announced as silent), Block (useConfirm, `POST /social/blocks` with the card's user ref). Sent: alias, status (No response yet / Expired / Accepted: name @handle), Withdraw while waiting. Every action edits local state and is announced in a polite live region (no reload).
- API: `getInvitesAPICall`, `respondInviteAPICall`, `blockPersonAPICall` in `util/api/social.api.js`. Texts `common.community.invites.*`, `section.*`. Tests: `communityInvites.test.js` (7, incl. axe). Header badge for pending invites is I-06.17.

## Value

Users manage received and sent invites in one place.

## Acceptance criteria

- [x] States update without reload

