# B-075 · Community: no "Report" on suggestion cards or received invites — only from a contact's menu

| Field | Value |
|-------|-------|
| **ID** | B-075 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S3 Minor |
| **Area** | Frontend · `components/community/Discover.js`, `Invites.js` (report dialog lives in `ContactActions.js`) |
| **Found in** | /app/community, /app/community/invites (COM-026) |
| **Related tasks** | I-06.x moderation |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Found by the automated test-plan run (Playwright against the `coresync-e2e` stack).
- Fixed. ReportDialog takes a `targetRef` (card_id) and an `afterReport` hook; Report button on Discover cards (context card, then Not interested) and received invites (context invite, ref_id = invite id, then silent decline; 404 ignored); Also block still optional. No backend change: /social/reports and /social/blocks already resolve candidate refs. Tests: communityDiscover/communityInvites [B-075]; testplan COM-026/026b (report from an invite → declined, abuse_reports row) pass on the E2E stack.


## Description

The plan says a person can be reported "on a card, invite or chat". Cards offer only Invite / Not interested; a received invite offers Accept / Decline / Block. Report exists only in Contacts › "More actions for <name>" (and the chat header menu), so someone who gets an abusive invite note can block but not report it without first accepting.

## Steps to reproduce

1. Advanced user with suggestions: Community › Discover — look at a card's buttons.
2. Receive an invite with a note: Community › Invites › Received — look at the buttons.

## Expected

"Report" on cards and received invites, opening the same report dialog (reasons, note, "Also block") (COM-026).

## Actual

Card: "Invite", "Not interested". Invite: "Accept", "Decline", "Block". No Report.

## Analysis

Reuse the report dialog from `ContactActions.js`; the API (`POST /social/reports`) takes the card/invite reference (`social/refs.py`). Reporting an invite should also decline it.

## Acceptance criteria

- [x] Report available on cards and received invites
- [x] Report from an invite hides it and reaches moderation
- [x] E2E: report from an invite
