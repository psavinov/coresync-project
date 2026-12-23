# SR-23 · Privacy by design and transparency

| Field | Value |
|-------|-------|
| **ID** | SR-23 |
| **Type** | Review |
| **Status** | ✅ Done |
| **Phase** | P5 · Data privacy (GDPR) |
| **Estimate** | 0.5 d |
| **Depends on** | SR-21, SR-22 |
| **Standards** | GDPR Art. 12–14, 25; EU AI Act Art. 50; EAA statement |
| **Related tasks** | plan 13 §13.1, §13.5 |
| **Owner** | Claude (review pass) |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Scope confirmed: code paths, routes and data listed
- [x] 2. Review checklist walked (every item ticked or marked N/A with a reason)
- [x] 3. Suspected issues verified (PoC, test or config evidence)
- [x] 4. Findings filed as `Findings/SF-NNN-*.md` and listed below
- [x] 5. Summary written, outputs saved, review marked ✅

### Resume notes

- **Update:** "open" below means at the time of this review. Now: fixed: SF-016, SF-039.
- Done. SF-039 (High) open: no legal pages published; it also carries the disclosures SR-21/22 found missing and the just-in-time notice. No inline fix (needs legal text).

## Objective

What we tell users is true, defaults are the most private option, and users can understand and control their data.

## Scope

**In:**

- Privacy policy, terms, cookie notice, in-app notices, settings defaults, AI disclosures, consent UIs, help center

**Out:** see README rules of engagement.

## Review checklist

- [x] Policy vs reality → **no privacy policy, terms or cookie notice exist**; sign-up asks for agreement without a link, re-consent links `/terms` and `/privacy` which render NotFound → **SF-039 (High)**. In-app statements checked instead (table below): all true
- [x] Defaults → profile private (`discoverable=False`, needs explicit matching consent), analytics off (no actor), AI off (`ai_opt_in` absent), marketing switch off at sign-up, community setup checkbox unticked; reminders/service mail on (core function, unsubscribable per category)
- [x] Consent UI → no pre-ticked boxes (sign-up `subscribeToNews=false`, `agreeWithTerms=false`, community `agreed=false`); granular kinds; withdrawal is one switch in Settings, as easy as granting; records store server version + timestamp + hashed IP + source. Re-consent offers Accept or Log out (terms are a contract condition, so no "reject and continue" is expected)
- [x] Just-in-time notices → matching (consent step + help text), AI (Settings help text says what is used and that nothing leaves our servers), analytics (help text). **Missing where values/goals are first written** (free text that can reveal special-category data; no hint that it's private and not used for matching without consent) → recommendation inside SF-039
- [x] AI disclosure → every draft labelled "AI suggestion", nothing applied until accepted, opt-in off by default, in-house engine (SR-11); EU AI Act Art. 50 chatbot duty N/A (no conversational agent)
- [x] Translations → all consent, privacy and AI strings exist in en/ru/es (key comparison: no missing keys; extras are plural forms); legal texts themselves don't exist yet (SF-039). Meaning of ru/es strings not reviewed by a native speaker here (owner's RU/ES read-through, I-01.17)

**In-app privacy statements vs reality**

| Statement (en) | Where | Reality | OK |
|---|---|---|---|
| "Your plan is private by default. Analytics only identify you if you turn it on… rotating pseudonym, never your name or texts." | Help › FAQ | no actor without consent; HMAC with rotating salt; props schema-limited | ✅ |
| "Off: we only count anonymous, aggregated usage." | Settings › Privacy (analytics) | events have no actor; a session-scoped random id is kept in sessionStorage (not linked to the account) | ✅ (disclose the session id in the cookie notice) |
| "It never uses your name, email, birthday or location… runs on our own servers… Turning this off also deletes saved drafts." | Settings › Privacy (AI) | `ai/context.py` builds from values/goals/actions/check-ins; in-house engine; withdrawal drops `ai_cache` and `ai_summary` | ✅ |
| "Others never see your name, photo or goal titles until you both accept an invite." | Community setup consent | Discover cards: opaque `card_id`, alias, catalogue value names (only if shown, SF-016 fixed), bio the user wrote; no id, handle, name, photo, goal titles | ✅ |
| "Turning it off hides you and removes you from everyone's suggestions." | Social privacy | `discoverable=False` + `purge_match_candidates` | ✅ |
| "Declining is silent" / "never told who reported them" | Help › Community safety | invite decline sends nothing; reports don't expose reporter | ✅ |
| "If you move to a smaller plan, nothing is deleted at once… deleted after 30 days" | Help › Plans | `report/retention.py` hide then purge after 30 d | ✅ |
| "Questions: info@coresync.me" / export README | Data export | contact exists (Contact section) | ✅ |

## Method & tools

manual walkthrough in each language

## Outputs

- Policy-vs-reality diff: table in the checklist above (no policy exists, so in-app statements were checked)
- Findings filed: SF-039

## Findings

| ID | Finding | Severity | Status |
|----|---------|----------|--------|
| [SF-039](Findings/SF-039-legal-pages-not-published.md) | No privacy policy, terms or cookie notice; sign-up/re-consent point to missing documents | High | ⬜ Open |

## Summary

**Covered:** sign-up, re-consent, community setup, Settings › Privacy and Social privacy, help center, AI
labels, defaults of every consent kind and social setting, locale coverage of consent texts.

**Solid:** privacy by default everywhere it matters (profile, matching, analytics, AI, marketing); granular,
unticked, versioned consents that are as easy to withdraw as to give; every in-app privacy statement checked is
true; AI output is labelled and opt-in.

**Open:** SF-039 (High, blocks launch): the legal pages are the single biggest privacy gap of this review and
must also disclose SR-21/22 items (Google transfers, session analytics id, retention, restriction by request).
Not covered: legal correctness of future texts (needs counsel), native-speaker review of ru/es meaning.

## Acceptance criteria

- [x] Every checklist item is ticked or N/A with a reason
- [x] Every confirmed issue has an SF file; no finding lives only in notes
- [x] Outputs saved and linked above
