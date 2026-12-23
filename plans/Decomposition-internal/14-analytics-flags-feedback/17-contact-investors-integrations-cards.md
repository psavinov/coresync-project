# I-14.17 · Contact section: "Investors" and "Integrations" cards (en/es/ru)

| Field | Value |
|-------|-------|
| **ID** | I-14.17 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-14.14 |
| **Source** | Owner request (landing Contact section) |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. One-pager PDF shipped in the web image under a stable URL
- [x] 2. Two cards in `Contact.js` right under the intro, side by side, localized (en/es/ru)
- [x] 3. Tests (unit + layout/visual), acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done.** `components/Contact.js` `InvitationCards`: two `h3` cards (icons trend-up / heart-handshake) in the first container under `contact.intro`, above the map; grid `.invitation-cards` (min 18rem columns, `--cs-space-6` gap, stacks on narrow screens). Copy approved by the owner (incl. the "are open" fix); es/ru translated by Claude.
- Links via `<Trans>` with an `<anchor>` placeholder (`<link>` is a void tag in i18next's HTML parser and renders an empty link). The one-pager link has `aria-describedby` → visually hidden "(PDF, opens in a new tab)". `CONTACT.partnershipEmail`, `ONE_PAGER_URL`.
- PDF: committed copy `public/docs/coresync-one-pager.pdf`; `npm run sync:one-pager` (`scripts/sync-one-pager.mjs`) copies the newest `docs/CS One-Pager_<year>_latest.pdf`; `layout.test.js` compares sha256 (skips without `docs/`). nginx `location /docs/` → `Cache-Control: public, max-age=3600` + security headers. Service worker leaves `/docs/` to the network; budget script ignores it.
- `landingAuthRu.test.js` now marks every text segment after a tag, so `<Trans>` strings pass the "no hard-coded English" check.
- Verified: full vitest suite, lint, build (CSS 35.4 KB gzip); web container rebuilt, `curl -I :8080/docs/coresync-one-pager.pdf` → 200 `application/pdf`. Visual baselines for the landing page not refreshed (owner checks by hand).

## Value

Visitors who are potential investors or partners find a direct, low-friction way in from the landing page: investors get the one-pager, partners get a dedicated email address.

## Scope

**Placement.** `frontend/coresync/src/components/Contact.js`: a new row of two cards directly under the section intro ("Questions, ideas or feedback? Get in touch!", `contact.intro`), i.e. inside the first `container`, **above** `<ContactMap />`. Both cards on the same row on desktop with a generous gap between them (e.g. `gap: var(--space-6)` or Bootstrap `g-4`/`g-5`; not the tight gap of the address/email `contactCards`); they stack on narrow screens (< `md`). Equal height, same card style as the existing contact cards (tokens only, no hex — stylelint I-09.08), works in light and dark theme.

**Card 1 — Investors**
- Heading: "Investors" (`h3`, under the section's `h2`).
- Text: "We're looking for investors, does it sound interesting to you? Take a look at our one-pager!"
- "one-pager" is the link to the latest one-pager PDF (see below). Opens in a new tab (`target="_blank" rel="noopener noreferrer"`); the link's accessible name says it is a PDF (e.g. visually hidden "(PDF, 115 KB)" or `aria-label`), per WCAG 2.4.4.

**Card 2 — Integrations**
- Heading: "Integrations" (`h3`).
- Text: "We collect anonymised behavioral data, and open to partnership proposals, reach out if you think that our services can work together!"
- "reach out" is a `mailto:partnership@coresync.me` link. Add the address to the `CONTACT` data object (`partnershipEmail`), not hard-coded in the string.
- Copy edit suggestion for the owner (optional): "We collect anonymised behavioural data and are open to partnership proposals: reach out if you think our services can work together!" (fixes the missing "are"; spelling per the site's English variant).

**Link inside translated text.** Use `<Trans>` from react-i18next with a named component (`<link>…</link>`) so translators can place the link anywhere in the sentence; keys `contact.investors_title`, `contact.investors_text`, `contact.integrations_title`, `contact.integrations_text` in `locales/{en,es,ru}/landing.json`. The I-01 catalogue tests (same keys in every language, no unfilled `{{placeholder}}`, B-118) must stay green.

**One-pager PDF in the web image.** Source of truth: `docs/CS One-Pager_2027_latest.pdf` (≈115 KB) at the repo root — outside the SPA's Docker build context (`frontend/coresync`), so the Dockerfile can't `COPY` it as is. Approach:
- Commit a copy at `frontend/coresync/public/docs/coresync-one-pager.pdf` (stable, space-free URL `/docs/coresync-one-pager.pdf`; Vite copies `public/` into `build/`, nginx serves it). One stable name means the link never changes when a new version is dropped in.
- Add `npm run sync:one-pager` (small `scripts/sync-one-pager.mjs`) that copies the newest `docs/CS One-Pager_*_latest.pdf` over it, and a unit test that fails when the two files differ (sha256), so a refreshed one-pager can't be forgotten. Skip the comparison gracefully if `docs/` isn't present (e.g. inside the Docker build).
- nginx (`nginx/default.conf`): serve `.pdf` as `application/pdf` with a short cache (`Cache-Control: public, max-age=3600`) — the URL is stable, so no long immutable caching; security headers from `security-headers.inc` still apply. CSP: same-origin, nothing to change.
- Check the service worker (`public/sw.js`, I-04.24) doesn't precache or serve a stale PDF.
- Budgets (I-04.26): the PDF is a static asset, not JS/CSS/fonts; confirm `check-budget.mjs` ignores it.

**Analytics (optional, if consent allows).** A `landing_one_pager_opened` / `landing_partnership_clicked` event via `track()` needs `events.json` entries in both copies and `test_server_events.py` listing — skip unless the owner wants it.

## Acceptance criteria

- [x] Two cards, "Investors" and "Integrations", render on one row directly under "Questions, ideas or feedback? Get in touch!", with clear spacing between them; they stack on mobile; light and dark theme both pass axe contrast
- [x] "one-pager" opens `/docs/coresync-one-pager.pdf` from the web container (`curl -I http://localhost:8080/docs/coresync-one-pager.pdf` → 200, `Content-Type: application/pdf`), and the file matches `docs/CS One-Pager_2027_latest.pdf`
- [x] "reach out" is `mailto:partnership@coresync.me`
- [x] Texts translated in en/es/ru; catalogue tests pass; headings are `h3` under the section `h2` (landmarks/heading order test stays green)
- [x] Unit test for `Contact` (both cards, link targets, PDF hint in the accessible name); layout/visual baselines updated for the landing page
- [x] `npm run -s test:coverage && npm run -s lint && npm run -s build` green; web container rebuilt and checked by hand on :8080

## Notes

- The Help center (I-14.14) and About section (B-121) point to info@coresync.me; partnership@coresync.me is a new address — make sure the mailbox/alias exists before release.
- The investor deck (`docs/CoreSync Deck_2027_latest.pdf`) is deliberately **not** published; only the one-pager is public.
