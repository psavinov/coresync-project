# I-04.03 · Per-route titles, landmarks, skip link, heading order

| Field | Value |
|-------|-------|
| **ID** | I-04.03 |
| **Type** | UX |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-04.02 |
| **Source** | [`04-ui-ux-accessibility.md`](../../04-ui-ux-accessibility.md) §4.5 #9–11 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Localized `document.title` per route (strings in one table, ready for I-01 catalogue keys)
- [x] 2. `<main>`, labelled `<nav>`s, "Skip to content" link
- [x] 3. One h1 per route, ordered h2/h3; fix modal h4 titles
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `src/routes/routeTitles.js`: `ROUTE_TITLES` (one English table — I-01.07+ swaps in catalogue keys), `routeKey`, `pageHeading`, `documentTitle` ("<page> – CoreSync", landing = "CoreSync"), `useDocumentTitle`. `AppShell` titles every route except value/goal pages, which `CanvasShell` titles after the item (falls back to "Values" while loading). `index.html` title is now "CoreSync".
- Landmarks: `AppShell` wraps notices + routes in `<main id="content" tabIndex=-1>`; NotFound and IconPreview no longer render their own `<main>`. `SkipLink` (`components/shell/SkipLink.js`) is the first tab stop and focuses `<main>`. Navs: header "Main", tab bar "App sections", sidebar "Your values" (now a `<nav>`, was `<aside>` — a complementary inside main fails axe), breadcrumb "Breadcrumb".
- Headings: app routes get a visually-hidden h1 in `CanvasShell` (Today/Values/<value>/<goal>/Report/Settings); every `Modal.Title` is `as="h2" className="h4"` (it was a div styled h4 — no heading at all); report sections h5 → h3 `.h5`; Contact h3 → h2; notifications popover header h2.
- Tests: `src/__tests__/routes/a11y.test.js` runs axe-core (now a pinned devDependency) per route on landmark/heading/region rules. In jsdom the page-level rules (landmark-one-main, page-has-heading-one, bypass) always return "incomplete", so the test asserts one `<main>` and the h1 directly; `iframes: false` because of the map iframe.
- Open: confirm with a real browser + screen reader in I-04.22 (Playwright + axe).

## Value

Screen-reader and keyboard users can orient themselves and skip straight to content (WCAG 2.4.1, 2.4.2, 1.3.1).

## Acceptance criteria

- [x] axe reports no landmark/heading issues on each route (jsdom unit test; the browser run is I-04.22)

