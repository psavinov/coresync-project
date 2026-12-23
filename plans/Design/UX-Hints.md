# Clear and easy to use: UX principles and the hint system

Spec for DS-19…DS-23. Goal: a first-time user understands every screen without help, and the few hints that remain are **short, rare, dismissible for good, and switchable off entirely**.

## 1. What's there today

| Help surface | Where | Keep? |
|--------------|-------|-------|
| Onboarding wizard (intro → values → importance → goals → actions) | `src/canvas/OnboardingWizard.js` (I-04.17) | Keep; restyle; skippable already |
| Field help "?" expanders + "Learn more" to help pages | `FieldHelp.js` (I-04.11, I-14.14) | Keep: on-demand help is the right default |
| Help centre (Markdown, en/ru/es) | `src/help/` | Keep; link from hints |
| "What's new" dot + page | `src/whatsnew/` (I-14.15) | Keep; it *is* the announcement channel |
| Install prompt, email-verify banner, offline banner, staff MFA banner, micro-survey, upgrade prompts | `components/shell`, `survey`, `common` | Fold their show/dismiss rules into the hint rules (§4) so they never stack |
| Contextual "tips" for features | — | **Missing** → DS-20/DS-21 |

## 2. Principles: clarity before hints

A hint is a sign the UI failed to explain itself. Fix the UI first (DS-19, DS-22, DS-23); add a hint only when the concept is *new to most people* (weights, three target levels, alignment score) or the interaction is *invisible* (drag to reorder, swipe).

1. **Self-explaining labels:** verbs on buttons, nouns from the product glossary, no icons without text in primary places.
2. **Empty states teach:** every empty list says what it's for and offers the one action that fills it.
3. **Progressive disclosure:** show the 3–4 fields needed now; "More options" for the rest (repeat rules, reminders, sharing).
4. **Good defaults:** weight 3, reminder off, target levels pre-filled from the goal type where possible.
5. **Immediate, visible feedback:** optimistic updates, toasts with undo (I-04.04/06), inline validation (I-04.12).
6. **Consistency:** same action, same place, same word on every screen (Design-System §5).
7. **Forgiveness over confirmation:** undo instead of "Are you sure?" except for irreversible actions (account deletion).
8. **Recognition over recall:** show the value colour + name wherever a goal or action appears.

## 3. Hint tiers

| Tier | What | When shown | Dismissal |
|------|------|------------|-----------|
| **T0 · No hint** | The UI explains itself | — | — |
| **T1 · On demand** | `FieldHelp` "?" and "Learn more" links | Only when the user opens it | Collapses; nothing stored |
| **T2 · Contextual tip** | One short callout anchored to a feature, the first time it matters | Trigger rules in §4 | "Got it" = never again (per account); "Turn off tips" = no T2 tips at all |
| **T3 · Announcement** | "What's new" dot, plan/upgrade notes, system banners | Release-based / state-based | Existing rules, plus the shared budget in §4 |

Not used: multi-step product tours, modal "welcome" carousels, tooltips that hold the only copy of important information, hints during the onboarding wizard.

## 4. Rules for T2 tips (enforced by `useHints`, tested)

1. **Budget:** at most **1 tip visible per screen** and **2 per session**; never while a dialog, drawer, sheet, onboarding or another banner of T3 is open; not in the first 2 s after navigation.
2. **Trigger = relevance:** a tip appears only when the user is *at* the feature and it's *useful now* (e.g. the reorder tip appears when there are ≥ 2 values, not on an empty grid).
3. **Auto-retire:** a tip is marked seen when the user **does the thing** it explains (e.g. reorders once), even without clicking "Got it".
4. **Max 3 shows:** if ignored (not dismissed, not done) it retires after 3 sessions.
5. **Dismiss for good:** "Got it" stores the hint id in the account (server) so it never returns on any device; anonymous visitors use `localStorage`.
6. **Global switch:** "Turn off tips" link in every tip + **Settings › Appearance › "Show tips"** switch; **"Show all tips again"** button resets the dismissed list.
7. **Short:** title ≤ 40 characters, body ≤ 140, one optional "Learn more" link to the help page; translated (en, ru, es) with the pseudo-locale overflow test.
8. **Accessible:** rendered in the DOM next to its anchor (not a portal far away), `role="note"` with `aria-labelledby`, reachable by Tab after the anchor, Esc dismisses ("Got it" semantics), focus never moves to it automatically, `prefers-reduced-motion` respected, visible in forced-colours mode.
9. **Measured, privacy-safe:** `hint_shown`, `hint_dismissed`, `hint_done`, `hints_turned_off` events with the hint id only, through the existing consented analytics (I-14); used to delete tips nobody needs.
10. **Owned catalogue:** every hint id lives in one registry (`src/hints/registry.js`) with trigger, anchor, copy keys, retire event; the backend accepts only ids from the same closed list (test keeps them equal).

## 5. Storage and API (DS-20)

- User document: `ui_hints: { off: bool = false, dismissed: [hint_id] }` (closed enum, ≤ 50 entries; absent on older documents → defaults, no migration).
- `GET /api/v1/users/<user_id>` returns it; `PUT /api/v1/users/<user_id>/ui-hints` (same pattern as `/onboarding`) with `{dismiss: id}` / `{off: true|false}` / `{reset: true}`; unknown ids → 400; rate-limited like other profile writes; included in data export (GDPR) and erased with the account.
- SPA: `useHints()` keeps an optimistic local copy, syncs on login (merge local anonymous dismissals into the account once).

## 6. Tip catalogue (6; confirmed by DS-19; see `audit/ux-findings.md`)

| Id | Screen / anchor | Trigger | Copy (en) | Retires when |
|----|-----------------|---------|-----------|--------------|
| `values.reorder` | Values grid › first card's ⋯ menu | ≥ 2 values, second visit to Values | **Put first things first.** Drag a card, or use ⋯ › Move up, to order your values by priority. | Reordered once |
| `goal.targets` | Goal editor › Targets section (DS-23 puts it on the same form) | First goal editor opened | **Three levels.** Minimum is your floor, Target is the plan, Stretch is a great week. Start with a minimum. | First goal saved with ≥ 1 level |
| `today.swipe` | Today › first action row (**touch devices only**; replaces the permanent swipe text) | First Today with ≥ 1 action due | **Swipe to check in.** Right for Done, left for Skip. | First check-in (any method) |
| `map.overview` | Map view | First open | **The whole picture.** Values, goals and actions in one map; select any item to edit it. | Item selected once |
| `community.privacy` | Community › first visit | First open (if enabled) | **You decide what's shared.** People only see your alias and the values you choose. | Privacy settings opened or tip dismissed |
| `settings.tips` | Settings › Appearance › Show tips | Once, after the user dismisses 3 tips | **Tips are optional.** Turn them off here; you can bring them back any time. | Seen |

Cut by DS-19: `values.weight` (onboarding explains importance; DS-12 shows "Importance 4 of 5" on cards) and `report.alignment` (the report already explains the score inline).

Existing prompts (install, email verification, upgrade, micro-survey) join the same budget (rule 1) without changing their own logic.
