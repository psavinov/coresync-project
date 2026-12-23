# 6. Social interaction plan: matching, anonymous invites, contacts, chat, blocking

**Status:** implemented, but switched off and frozen until the conditions in [`docs/beta.md`](../docs/beta.md) are met · [tracker](Decomposition-internal/PROGRESS.md)

The text below is the original plan. "Today" and "current" describe the app before it was implemented.

> **Third-party services policy:** in-house and self-hosted open-source options are the default in this plan. Paid, free-tier or cloud services mentioned here are **last-resort alternatives only**: there's no need to implement them without the author's explicit consent. (Exceptions: the deployment platform choice in plan 0 §5, and Stripe for payments.)

Builds on plan 5 (profile, consent, discoverability), plan 3 (`template_key` on values/goals) and plan 7 (feature gating and limits).

## 6.1 User journey

1. **Opt in**: Settings › Social & privacy → consent to matching → choose intents and languages → `discoverable = true` (18+ and verified email required).
2. **Discover**: "People like you" shows **anonymous cards**:
   - a generated alias ("Curious Otter"), an abstract avatar in the user's top value colour;
   - **what you share**: "Family, Health, Growth · both looking for an accountability partner";
   - life stage, languages, country (city only if allowed), and a similarity badge ("Very similar").
3. **Invite**: pick a short preset message ("Want to keep each other accountable on our health goals?") or write ≤ 200 characters (no links, filtered).
4. **Receive**: the invitee sees an anonymous card of the *sender* (same rules) plus the message → **Accept / Decline / Block**.
5. **Accepted**: both sides now see each other's **display name, @handle and avatar** (plus the bio and fields their visibility settings allow). They become **contacts** and a **chat** opens.
6. **Declined**: silent. The sender sees "No response yet" until the invite **expires after 14 days** (no rejection notifications). No new invite to the same person for 90 days.
7. **Remove contact**: chat closed for both (history hidden), no notification. The pair can't re-match for 90 days.
8. **Block**: permanent and two-way. The blocked user never appears in your suggestions, invites or search, and you never appear in theirs. Existing contact and chat are closed. The blocked user isn't told. Unblock is possible from Settings › Blocked users (still no re-match for 90 days).
9. **Report**: available on cards, invites and chats → moderation queue (admin API).

## 6.2 Matching engine

### Inputs (from plan 5 `profiles.derived` and the user's data)
- **Values vector** `V_u`: template keys of the user's values weighted by normalised importance (custom values mapped to the nearest templates via plan 3 keyword/embedding mapping).
- **Goal vector** `G_u`: goal template ids plus value categories of the user's goals (horizon-aware).
- **Intents** `N_u`, **languages** `L_u`, **country / timezone**, **life stage**, **age bracket**, **activity** (last active, streak).

### Hard filters (never violated)
- Both users `discoverable` with valid matching consent, both 18+, both verified, account age ≥ 7 days.
- **Not blocked in either direction**; not already contacts; no pending invite either way; not in a 90-day cooldown (declined, expired or removed).
- At least one shared language.
- The candidate's `invites_from` allows the viewer (e.g. `same_country`).
- Not suspended by moderation.

### Score (0–1)
```
score = 0.45·cos(V_u, V_c)                 # shared values, weighted by importance
      + 0.20·jaccard(G_u, G_c)             # similar goals / categories
      + 0.15·intent_fit(N_u, N_c)          # same intent = 1; mentor↔mentee complement = 1; partial = 0.5
      + 0.10·proximity(country/timezone)    # same city 1, same country .7, ±2h timezone .4
      + 0.05·life_stage_match
      + 0.05·activity(c)                    # recently active, consistent users first
```
A **match explanation** is produced from the top contributors (e.g. shared values and goal categories), which is what the cards show. Weights live in a versioned config for tuning.

### Computation & scale
- **Candidate generation via an inverted index**: `value_key → [discoverable user ids]`. For a user, take people sharing ≥ 2 of their top-5 values, cap at 2,000 per user, then score them and keep the top 50 in `match_candidates`. Fine up to ~100k–500k discoverable users on MongoDB.
- **When**: a worker job recomputes a user's candidates on opt-in, on profile/value changes (debounced 10 min) and nightly for active users. It also updates the affected rows of others. On block, remove, consent withdrawal or account deletion, purge rows immediately (synchronously).
- **Later**: semantic similarity for custom values and goals with **in-house embeddings**: an open-source multilingual sentence model run in the worker, vectors stored in MongoDB, and top-k cosine search through an in-process index (FAISS / hnswlib), rebuilt by the matching job. A managed vector search (e.g. Atlas Vector Search) is a last resort and needs the author's consent.

### Privacy safeguards
- Aliases are **per pair** (`hash(viewer, candidate, salt)` → alias dictionary), so the same person has different aliases for different viewers and can't be tracked across lists.
- Anonymous cards never show the handle, name, avatar photo, exact age, city (unless allowed), bio, or goal titles (only categories and template-based goals).
- **k-anonymity**: rare attribute combinations are generalised (city → country if fewer than 20 discoverable users in that city).
- No "seen your profile" tracking. Rate limits prevent enumeration (feed pages capped per day).

## 6.3 Data model

```text
match_candidates { user_id, candidate_id, score, shared: {values:[keys], goal_categories:[…], intents:[…]},
                   alias, computed_at, algo_version }      idx (user_id, score desc); TTL refresh 7 d

invites   { _id, from_user, to_user, status: pending|accepted|declined|expired|withdrawn|blocked,
            message, preset_id, alias_from, alias_to, created_at, responded_at, expires_at }
            unique partial idx: one pending per unordered pair;  TTL-like expiry job → expired

contacts  { _id, pair_key: "<minId>:<maxId>", users: [a, b], created_at, removed_at, removed_by }
            unique (pair_key) where removed_at is null

blocks    { _id, blocker, blocked, created_at, reason? }    unique (blocker, blocked)

cooldowns { pair_key, until, cause: declined|expired|removed|unblocked }   TTL on until

conversations { _id, contact_id, participants: [a, b], last_message_at, last_message_preview }
messages  { _id, conversation_id, sender, body (≤ 2000), created_at, edited_at?, deleted_at?,
            read_by: {userId: at} }   idx (conversation_id, created_at desc)

abuse_reports { _id, reporter, target_user, context: card|invite|message, ref_id, reason, note, status, created_at, handled_by }
```

Retention: messages are kept while the contact is active; when a contact is removed or blocked, messages are hidden for both and purged after 90 days (kept longer only if referenced by an open abuse report). Account deletion removes all of the user's social data.

## 6.4 API (all under auth; gated by plan 7 features)

| Endpoint | Description |
|----------|-------------|
| `GET /social/matches?cursor=` | Anonymous cards (paged, rate-limited) |
| `POST /social/matches/{candidateRef}/dismiss` | Hide a suggestion (30-day cooldown) |
| `POST /social/invites {candidate_ref, preset_id?, message?}` | Send (limits: `social.invites_per_week`; one pending per pair; filters) |
| `GET /social/invites?box=received|sent` | Lists (received shows sender anonymously) |
| `POST /social/invites/{id}/accept` · `/decline` · `/withdraw` | Accept creates the contact + conversation and reveals both profiles |
| `GET /social/contacts` · `DELETE /social/contacts/{id}` | List / remove contact |
| `POST /social/blocks {user_ref}` · `GET /social/blocks` · `DELETE /social/blocks/{id}` | Block (from card, invite, contact or chat; `user_ref` is an opaque reference, not a raw id) · list · unblock |
| `GET /social/conversations` · `GET /social/conversations/{id}/messages?before=` · `POST …/messages` · `POST …/read` | Chat |
| `POST /social/reports` | Report abuse |
| `GET/PATCH /admin/social/reports…`, `POST /admin/users/{id}/suspend` | Moderation (plan 7 admin) |

`candidate_ref` / `user_ref` are **opaque signed tokens** (HMAC of viewer + target + expiry), so raw user ids are never exposed before acceptance.

## 6.5 Chat transport

- **v1: HTTP polling** (every 5 s while a chat is open, 60 s for the unread badge) with `ETag`/`since` cursors. It's simple, works through every proxy, and is fine for early traffic.
- **v2: WebSocket** (Flask-SocketIO with gevent, or a small separate Node/Go service) with Redis pub/sub across instances. The same REST endpoints stay the source of truth.
- **Notifications**: badge in the header, Web Push (plan 4 PWA) and an email digest (daily/weekly per `profiles.notify`).
- Messages are plain text (emoji ok). Link previews are off; links are shown but not auto-linked until trust grows (anti-phishing).

## 6.6 Safety & moderation

- **Eligibility**: 18+, verified email, account ≥ 7 days old, at least 3 values (real users, not bots).
- **Rate limits** (plan 7): invites per week by role, messages per minute, feed pages per day.
- **Content filters**: profanity and slur lists per language (EN/RU/ES), link and phone/email detection in invites (blocked) and first messages (warned), spam heuristics (same text to many users).
- **Reporting**: one tap. Reported users are auto-hidden from the reporter; after N independent reports, auto-suspension of social features pending review.
- **Moderator role** (plan 7) with an admin API to review, warn, suspend or ban; every action is audit-logged.
- **Block guarantees** are tested: a blocked pair never shows up in `match_candidates`, invites can't be created either way, and existing conversations are closed.
- Safety tips on first use (don't share personal data early, meet in public places).

## 6.7 Frontend

New **Community** section (route `/app/community`):
- **Discover**: card list with "Why you match" chips, Invite / Not interested.
- **Invites**: tabs Received / Sent, anonymous cards, Accept / Decline / Block.
- **Contacts**: list with avatars, last message, overflow menu (Remove / Block / Report).
- **Chat**: thread view, composer, unread markers, "This is the start of your conversation" safety note.
- Header badge for pending invites and unread messages; all strings localized (plan 1); accessible live region for new messages.

## 6.8 Testing

- Unit: score function, filters, alias stability per pair, k-anonymity generalisation.
- Integration: full flow (discover → invite → accept → reveal → chat → remove → cooldown → block → never re-matched), privacy projections (no handle or name before acceptance), limits by role, filters per language.
- Property test: for random graphs of blocks and contacts, candidates never include blocked, contact or cooldown pairs.
- Load test: matching job on 100k synthetic users within the target time (< 10 min nightly).

## 6.9 Phases & estimates

| Phase | Scope | Est. |
|-------|-------|------|
| 1 | Data model, opaque refs, block/contact/cooldown rules + tests | 3 d |
| 2 | Matching engine v1 (inverted index, score, explanations, jobs) | 5 d |
| 3 | Invites (anonymous cards, presets, limits, expiry, filters) | 4 d |
| 4 | Contacts + chat v1 (polling), notifications badge, email digest | 5 d |
| 5 | Moderation (reports, admin endpoints, auto-suspend), safety copy | 3 d |
| 6 | Community UI (Discover, Invites, Contacts, Chat), localized + accessible | 6 d |
| 7 | WebSocket transport (when needed) | 4 d |
| **Total** | | **≈ 26 dev-days (+4 for real-time)** |

**Success metrics**: opt-in rate, invite acceptance rate, share of accepted pairs exchanging ≥ 5 messages, and **follow-through of users with an accountability contact vs. without** (the key hypothesis), plus reports per 1,000 messages (safety).
