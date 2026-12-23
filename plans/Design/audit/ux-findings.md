# DS-19 · UX friction audit

**Method.** I scripted a first-time user's core flow and ran it on the isolated E2E stack at 375 px (touch) and 1280 px, in Daylight and Night (4 runs, all green). The flow: landing → sign up → log in → onboarding (3 values, importance, own goal, first steps) → Today → Values → value → goal → goal editor (details, targets) → action with repeat + reminder → Today check-in → Report → returning Today.

Each step has a viewport screenshot plus metrics (visible primaries, primaries in view, tap targets < 44 px, words, banners) in `ux-walk/<width>-<theme>/` (`walk.json` + PNGs). Contact sheets are `ux-walk/_sheet-<width>-<theme>.jpg`.

The walk script was scratch tooling and isn't kept; the DS-01 audit config covers the screens.

**Limits.** A script doesn't hesitate, so "hesitation" below is judged from the screenshots: what's on screen when the next step is needed, and whether the next action is visible. No product funnel data was used: the dashboard (I-14) has no activation funnel yet.

## Findings (fix tier · owner)

Tiers: **copy** = DS-22 · **disclosure/defaults** = DS-23 · **layout** = DS-15 (templates), DS-13/14 (components) · **tip** = DS-21 · **bug/item** = DI-NNN. A tip is used only for a concept or an invisible interaction, never to patch layout.

| # | Where | What happens | Severity | Tier → owner |
|---|-------|--------------|----------|--------------|
| F1 | Mobile, logging in from the menu | The menu panel **stays open over the app** after login (onboarding is hidden behind it) | High | bug → **DI-006** |
| F2 | Mobile, onboarding + every app page for a new visitor | The cookie banner covers the bottom of the page; onboarding **Next can't be tapped** (Playwright: "cookie banner intercepts pointer events") until the banner is answered | High | bug/layout → **DI-007**, DS-13 |
| F3 | All app pages, unverified users | The email-confirm banner takes ~25 % of the first screen at 375 (5 lines, full address) on **every page**; dismissing it isn't remembered across pages | Medium | layout → DS-13 (compact one-line banner, remembers dismiss per session), copy → DS-22 ✅ (3da87b7: one short sentence) |
| F4 | Onboarding | The step list (Welcome · Values · Importance · Goals · Actions) is plain small text with no current-step indicator. The visible heading is h2 (h1 is "Welcome", hidden) | Medium | layout → DS-15 ✅ (stepper with "Step 2 of 5") |
| F5 | Onboarding goals and actions steps | A long radio list per value pushes **Next/Finish below the fold** at both widths (primaries in view: 0). Radios are 16 × 16 px | Medium | layout → DS-15 ✅ (sticky footer in wizard/editor template), DS-11 (24 px radio, full-row label hit area) |
| F6 | Landing, 375 | Sign up is only in the menu; the only visible CTA is a 30 px ghost pill "GET STARTED" | Medium | layout → DS-17 ✅ (Dawn CTA, D7) |
| F7 | Sign-up dialog | A 7-field form; date of birth as a bare native `dd/mm/yyyy` input with no reason given; the Altcha "Verifying…" state shows inside the form | Low | copy → DS-22 ✅ (DOB help text), DS-11 (date field) |
| F8 | App pages | No visible page title or purpose line (h1 is visually hidden on Today, Values, Report, goal pages); the user relies on the nav highlight | Medium | layout → DS-15 ✅ (page header: title + one-line purpose + primary) |
| F9 | Today right after onboarding | The insight "1 goal has no clear targets · Open report · Hide for 30 days" appears **on the first minute**, before the user did anything | Medium | disclosure → DS-23 ✅ (no insights in the first 7 days or before the first check-in) |
| F10 | Goal detail | Edit · Mark as achieved · Delete sit side by side as equal outline buttons. Each of the 3 levels shows "No target set yet" plus a full-width "Mark … reached" button even when empty | Medium | layout → DS-10/DS-15 ✅ (Delete into ⋯, one primary), disclosure → DS-23 ✅ (empty level = one "Add a target" link) |
| F11 | Goal editor | Targets sit on a second tab, so a user who fills the first tab and saves never sees them | Medium | disclosure → DS-23 ✅ (targets as a collapsible section on the same form, Minimum open) + tip `goal.targets` |
| F12 | Action editor | "Summary" label is jargon; "Date" and time default to *now*; the reminder help is a 3-line sentence with a settings path | Low | copy → DS-22 ✅ ("What will you do?", shorter help), defaults → DS-23 ✅ (default time: next full hour) |
| F13 | Value editor | Importance starts at 1 (onboarding starts at 3) | Medium | defaults → **DI-005**, DS-23 ✅ |
| F14 | Report | 3 filled primaries (Add targets, Review importance, Plan an action) on one screen; "Hide for 30 days" ×3 | Low | layout → DS-15 ✅ (one primary; rest secondary), copy → DS-22 ✅ ("Hide"; undo toast already there) |
| F15 | Mobile, everywhere | Many tap targets under 44 px: small buttons 31 px high (Edit goal, Mark … reached, Resend link, cookie buttons), "Add action for …" links 23 px, the "Back to …" link 24 px, 16 px radios, avatar 20 px high | Medium | layout → DS-10 (sm = 32 px is desktop-only; touch ≥ 44 px), DS-11 |
| F16 | Header | Red dot on the bell for a brand-new user (informational inbox items) | Low | layout → DS-13 (neutral count badge; red only for problems) |
| F17 | Mobile menu | Language and theme are icon-only dropdowns (🌐 EN ▾, 🖥 ▾) with uppercase items | Low | layout → DS-14 (labelled rows "Language: English", "Theme: System") |
| F18 | Night | Amber banners turn muddy brown, and elevation is hard to see (cards and page within a few %) | Medium | DS-05 (Night v2) |
| F19 | Today, touch | "Swipe right for Done, left for Skip" is permanent text above the list (touch only, correct). It's useful once and then noise | Low | tip → `today.swipe` (retires on first swipe or check-in) |

What works and stays: onboarding resumes after reload; the check-in toast with Undo; Done/Skip as two clear buttons; inline "How it's calculated" on the report score; field help behind "More about this field".

## Tip catalogue: decision (replaces `UX-Hints.md` §6 draft)

Cut 2 of the 8 draft tips (fix-first principle) and renamed 2; **6 tips** remain:

| Id | Decision | Reason |
|----|----------|--------|
| `values.weight` | **Cut** | Onboarding's importance step explains 1–5. The card fix (DS-12: "Importance 4 of 5" as text + dots) removes the need |
| `values.reorder` | **Keep** | Drag and ⋯ › Move up are invisible interactions; order drives the report |
| `goal.targets` | **Keep** (F11) | Three levels is the core concept and isn't obvious |
| `today.checkin` → `today.swipe` | **Renamed, touch only** (F19) | Replaces the permanent swipe text; the "skip is honest" copy moves into the empty/first-run state (DS-22 ✅: Today before the first check-in) |
| `report.alignment` | **Cut** | The report already explains the score inline ("How well your effort matches… 100 means a perfect match") |
| `map.overview` | **Keep** | First map open; selecting a node to edit is invisible |
| `community.privacy` | **Keep** | Privacy concept, first community visit |
| `settings.tips` | **Keep** | Shown once after 3 dismissals |
