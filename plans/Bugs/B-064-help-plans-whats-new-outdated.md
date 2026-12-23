# B-064 · Help › Plans and What's new are out of date (prices, Premium features, "Settings › Security")

| Field | Value |
|-------|-------|
| **ID** | B-064 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S3 Minor |
| **Area** | Frontend · help content (`src/help`), what's new (`src/whatsnew`) |
| **Found in** | /help/plans, /whats-new (PUB-018, PLN-001) |
| **Related tasks** | B-045 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Found by the automated test-plan run (Playwright against the `coresync-e2e` stack).
- Fixed. Plans article (EN/RU/ES) rewritten from the Pricing cards and role seed: prices, chat, AI drafts 3/20, contacts/invites per plan, webhooks; calendar export/feed moved to 'on every plan'; RU plan name now Продвинутый like the card. What's new: 'Settings › Account' and a entry (AI coach, plans, community, calendar feed/import, offline check-ins); LATEST_RELEASE bumped. Test: helpCenter.test.js [B-064].


## Description

The Plans article doesn't match the landing Pricing cards and real limits; What's new points to a settings tab that no longer exists.

## Steps to reproduce

1. Open /help/plans and compare with the landing Pricing section and the README limits table.
2. Open /whats-new, first entry.

## Expected

Plans: Free, Advanced ($2.99) and Premium ($7.99) with what each includes (chat, 3/20 AI drafts a day, invites/contacts, webhooks), matching the cards. What's new refers to existing UI.

## Actual

No prices; Advanced misses chat and 3 AI drafts; Premium says "AI features as they arrive" (cards: "AI coach: up to 20 drafts a day", unlimited contacts, 30 invites/week, webhooks); Free lists "Google Calendar export" not on the card. What's new: "Turn it on in Settings › Security" — the tab is now Account. No entries (Pricing, community, chat…).

## Analysis

Update the EN/ES/RU help articles from the role seed (migration 0058) and add recent What's new entries.

## Acceptance criteria

- [x] Plans article matches pricing cards and limits in all 3 languages
- [x] What's new mentions Settings › Account and recent features
