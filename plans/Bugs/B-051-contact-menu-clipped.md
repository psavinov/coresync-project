# B-051 · Contacts: the contact card's ⋯ menu is cut off when there's only one contact

| Field | Value |
|-------|-------|
| **ID** | B-051 |
| **Type** | Bug |
| **Status** | ✅ Fixed |
| **Severity** | S2 Major |
| **Area** | Frontend · Community contacts (`community/Contacts.js`, `community/Chat.js`), global `section` rule in `styles/base.css` |
| **Found in** | Community › Contacts › ⋯ on a contact card |
| **Related tasks** | I-06.22, B-011 |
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

With a single contact, opening the ⋯ menu (Remove contact / Block / Report) on its card shows only the top of the
menu: the rest is cut off where the Contacts section ends. With several contacts the section is tall enough, so
only the last card's menu could be clipped.

## Steps to reproduce

1. Have exactly one contact; open Community › Contacts.
2. Click ⋯ on the card: the menu is cut off just below the card.

## Expected

The whole menu shows over the page, whatever the length of the list.

## Root cause

`styles/base.css` keeps a legacy global rule `section { overflow: hidden }`. The Contacts list is a `<section>`, so it
clipped the dropdown (Popper places it below the toggle, inside the scrolling canvas, which has room; the section
itself ended ~40 px below the card).

## Fix

- `Contacts.js`: the section gets Bootstrap's `overflow-visible`. `Chat.js`, whose header carries the same menu,
  gets it too. The global rule stays (other pages rely on it); this is the same kind of clipping as B-011.

## Tests

- `communityContactsChat.test.js`: "[B-051] the contacts section doesn't clip the ⋯ menu".
- Frontend component and util suites green (576 tests). Checked in a real browser on the E2E stack with one
  contact: before, the section (overflow hidden) ended at 429 px while the menu ran to 507 px; after, nothing clips it
  and all three items show.
