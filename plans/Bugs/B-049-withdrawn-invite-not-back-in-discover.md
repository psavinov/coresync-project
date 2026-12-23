# B-049 · A withdrawn invite doesn't bring the person back to Discover

| Field | Value |
|-------|-------|
| **ID** | B-049 |
| **Type** | Bug |
| **Status** | ✅ Fixed |
| **Severity** | S3 Minor |
| **Area** | Backend · social invites (`social/invites.py` withdraw) |
| **Found in** | Community › Invites › Sent › Withdraw, then Discover |
| **Related tasks** | I-06.08, I-06.12 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Done.

## Description

Sending an invite removes the pair from both people's "People like you" lists (`purge_pair`). Withdrawing a pending
invite frees the pair (no cooldown, by design), but nothing rebuilt the lists, so the card stayed gone until the
nightly matching run (03:40) or some later profile change.

## Steps to reproduce

1. As Premium, Community › Discover › Invite a card › Send invite: the card leaves the list (expected).
2. Invites › Sent › Withdraw, then Discover: the card isn't there.

## Expected

The person is suggested again straight away (in both directions), and can be invited again (weekly limit permitting).

## Fix

- `withdraw_invite`: when a really pending invite becomes `withdrawn`, `recompute_for(sender)` runs at once; it
  rebuilds the sender's list and re-adds the sender to the recipient's list (step 4 of the matching run). A failure is
  logged and doesn't fail the withdraw (the nightly run catches up). Withdrawing a declined or blocked invite changes
  nothing: the cooldown keeps the pair apart, as before.

## Tests

- `test_social_invites.py::test_withdrawn_invite_puts_the_pair_back_in_both_discover_lists` (fails without the fix);
  the declined-invite test also checks the pair stays out of the list.
- Full backend suite green (2294 passed, API contract check). Checked on the local stack through the UI as Premium:
  invite → card gone → withdraw → card back in Discover.
