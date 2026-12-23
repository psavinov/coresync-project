# SR-12 · Social features: matching, messaging, visibility, moderation

| Field | Value |
|-------|-------|
| **ID** | SR-12 |
| **Type** | Review |
| **Status** | ✅ Done |
| **Phase** | P3 · Feature deep dives |
| **Estimate** | 0.5 d |
| **Depends on** | SR-06 |
| **Standards** | LINDDUN, GDPR Art. 9 & 35 (DPIA), EU DSA |
| **Related tasks** | plan 06, I-13.11, I-13.19 |
| **Owner** | Claude (review pass) |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Scope confirmed: code paths, routes and data listed
- [x] 2. Review checklist walked (every item ticked or marked N/A with a reason)
- [x] 3. Suspected issues verified (PoC, test or config evidence)
- [x] 4. Findings filed as `Findings/SF-NNN-*.md` and listed below
- [x] 5. Summary written, outputs saved, review marked ✅

### Resume notes

- **Update:** "open" below means at the time of this review. Now: fixed: SF-016; open: SF-015, SF-017.
- Done. SF-016 fixed (commit `[SF-016]`), SF-017 open (needs copy/legal with E-13.08). DPIA itself is E-13.06 (not started).

## Objective

Matching on special-category data is the highest privacy risk in the product. Confirm it leaks nothing beyond what the user consented to share.

## Scope

**In:**

- Profiles, matching, search, messaging/chat, blocking, reporting, moderation tools, location features

**Out:** see README rules of engagement.

## Review checklist

- [x] Matching only with Art. 9 consent; withdrawal immediate → eligibility needs `social.consent_matching_values.granted` (both sides, `social/eligibility.py`); withdrawing sets `discoverable=false` and deletes every `match_candidates` row with the user on either side (`auth/consents.purge_match_candidates`); Discover re-checks `see_decision` on read and purges stale rows (`discover._page`)
- [x] Inference attacks → cards are anonymous (per-viewer AES-GCM refs, per-viewer aliases, no id/handle/name; existing test). Score/badge and "why" are derived from values by design (consented matching; a card already implies ≥ 2 shared top values). **`labels.values` named shared values of candidates who hide them → SF-016 (fixed)**. Ordering uses score + alias key (no id). Differencing with crafted profiles is bounded by the 7-day account age, verified email, ≥ 3 values and 3–10 pages/day
- [x] Location → only `country` + GeoNames `city_id`, both behind `show.city`; city generalised to country when fewer than K discoverable people share it (`aliases.card_location`); no coordinates or distances in any social response (places `lat/lng` used only for the city picker)
- [x] User enumeration → no search or profile-by-handle endpoint; every social route takes a viewer-bound ref; unknown/forged/blocked/someone else's refs → the same 404 (`controller.resolve_person`, `discover.dismiss`); handle uniqueness on PATCH profile reveals only that a handle exists (handles are shown to contacts only)
- [x] Chat → bodies and previews encrypted at rest with AAD per message/conversation (`util.field_crypto`, I-13.19; key handling reviewed in SR-16); closed/blocked conversations → 404; SSE `chat.*` events carry ids only. Moderators: report detail shows the report, the target's report history and social standing, **no message access** (`moderation_controller.py`). Attachments: N/A, chat is text only
- [x] Block → `social.rules` gives BLOCKED first for see/invite/message, both directions; block purges candidates, blocks pending invites, closes contact + conversation; blocked person not told (404 everywhere); no notification on block. Escape by re-registration already SF-015
- [x] Under-18s → `may_use_social` (18+, fails closed on missing DOB) in eligibility, checked for both sides on every see/invite and in every matching run (`test_age_gate.py`)
- [x] DSA → notice-and-action: report endpoint (20/h, never plan-gated), auto-hide, auto-suspend after 3 independent eligible reporters, moderation queue; actions audited (`report.view/lookup/update`, `social.warn/suspend/ban/lift` with before/after, notes not copied). **No statement of reasons (ground, automated, redress), no notice on auto-suspension, no contest path → SF-017**; policy side tracked as E-13.08
- [x] DPIA → none exists (`docs/` has no DPIA; E-13.06 ⬜ not started) while social has shipped. Not filed again (tracked, same as RoPA in SR-01); listed as a launch blocker for SR-25. Inputs for it: data map (SR-01), this checklist, SF-015/016/017

## Method & tools

two/three test accounts, scripted differencing

## Outputs

- Findings filed: SF-016 (fixed), SF-017
- DPIA delta notes: Summary below (for E-13.06)

## Findings

| ID | Finding | Severity | Status |
|----|---------|----------|--------|
| [SF-017](Findings/SF-017-social-sanctions-no-statement-of-reasons.md) | Social sanctions lack a DSA statement of reasons; auto-suspension sends no notice | Low | ⬜ Open |
| [SF-016](Findings/SF-016-discover-labels-leak-hidden-values.md) | Discover `labels.values` named shared values of candidates who hide them | Low | ✅ Fixed |

## Summary

**Covered:** consent gating and withdrawal, the rules engine (block/eligibility/cooldowns/reports), Discover cards and
labels, refs, location generalisation, chat encryption and visibility, moderation surface, age gate.

**Solid:** one rules module answers every see/invite/message decision with block-first ordering; viewer-bound
encrypted refs and per-viewer aliases; uniform 404s that hide blocks; k-anonymous city; chat ciphertext at rest and
id-only live events; moderators can't read chats.

**DPIA delta notes (for E-13.06):** processing = matching on value keys (Art. 9 risk) with explicit consent;
recipients = other eligible users (anonymous cards → handle after accepted invite); mitigations as above; residual
risks: inference from score/why (inherent, consented), re-registration escape (SF-015), transparency of sanctions
(SF-017), self-declared DOB (accepted in SR-10).

**Not done:** scripted multi-account differencing against the running stack (left for SR-24); DPIA document itself
(E-13.06).

## Acceptance criteria

- [x] Every checklist item is ticked or N/A with a reason
- [x] Every confirmed issue has an SF file; no finding lives only in notes
- [x] Outputs saved and linked above
