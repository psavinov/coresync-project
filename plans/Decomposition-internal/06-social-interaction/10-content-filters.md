# I-06.10 · Content filters for invites and messages

| Field | Value |
|-------|-------|
| **ID** | I-06.10 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | — |
| **Source** | [`06-social-interaction.md`](../../06-social-interaction.md) §6.6 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Profanity/slur lists per language
- [x] 2. Link, phone and email detection (blocked in invites, warned in first messages)
- [x] 3. Same-text-to-many spam heuristic
- [x] 4. Tests per language
- [x] 5. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done:** `backend/src/social/content_filter.py`: `check_text(text, "invite"|"message", first_messages)` → `FilterResult(action allow/warn/block, reasons)`; `spam_check` / `record_sent` (same normalised text to ≥ 5 different people in 24 h → SPAM; `content_fingerprints` stores hashes only, TTL 7 d, migration **0046_content_fingerprints**, erased with the account both as sender and recipient). Word lists `social/content_lists/{en,ru,es}.txt` (+ README): `slur`/`profanity` × `word`/`stem`; Russian stems also after common prefixes, never mid-word. Normalisation: case, accents (ñ kept), ё→е, leet digits/symbols, Latin look-alikes in Cyrillic words, runs of 3+ letters, spaced-out letters joined. **Policy choices (tunable):** slurs blocked everywhere; profanity blocked in invites only (adults may swear with contacts); links/emails/phones blocked in invites and warned in a sender's first 3 messages; @handles blocked in invites only. Tests `backend/test/test_content_filter.py` with clean "Scunthorpe" samples per language (cocktail, shiitake, страхуй, колебать, скипидар, cono, tortillería, putativo…). Not wired yet: invites (I-06.11) and chat must call it. **Owner action:** native-speaker review of the ru/es lists.

## Value

Blocks slurs, spam and phishing links in EN/RU/ES before they reach anyone.

## Acceptance criteria

- [x] Known bad samples are blocked; clean samples pass

