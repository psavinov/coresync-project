# CS-02 · Behaviour safety net: characterization, contract and visual baselines

| Field | Value |
|-------|-------|
| **ID** | CS-02 |
| **Type** | Simplification |
| **Status** | ✅ Done |
| **Phase** | P0 · Baseline & safety net |
| **Estimate** | 1.5 d |
| **Depends on** | CS-01 |
| **Related tasks** | — |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Simplification/sync-simplification.py`.

- [x] 1. Area scoped: files and metrics for this area noted
- [x] 2. Candidates identified and filed as `Items/SI-NNN-*.md`
- [x] 3. Items prioritised (payoff vs risk), order agreed
- [x] 4. All P1 items done, each with zero behaviour diff (`make verify-no-change` green)
- [x] 5. Summary + metrics delta for the area written, task marked ✅

### Resume notes

- Done in 0336131 + c93456e. `make verify-no-change` green at c93456e. **Open:** the visual suite (`VISUAL=1`) couldn't be re-run: the Docker VM disk is full (Mongo: "No space left on device"); the E2E stack was reset in the attempt. Owner to free Docker space, then run `VISUAL=1 make verify-no-change` once to confirm the screenshot baseline is green before CS-11/CS-14 start.

## Objective

"No functionality change" must be provable. Build the nets that would catch a behaviour change before any refactor lands.

## Scope

**In:**

- Unit/integration suites, E2E, API responses, UI rendering, i18n, emails, jobs

**Out:** Writing new features or fixing bugs (file them as B-NNN instead)

## Checklist (angles)

_Not counted in the tracker. Tick when looked at; write `N/A: reason` when it doesn't apply._

- [x] Coverage report: backend 94.5 %, frontend lines 96.9 % / branches 89.4 %. All 20 hotspots ≥ 93 % lines, ≥ 88 % branches: none under 80 %. Under 80 %: `jobs/*` wrappers (46–78 %) and `util/api/*.api.js` (30–79 %), now covered by the job and request nets below
- [x] Characterization: no hotspot under the threshold; added `src/__tests__/api/requests.characterization.test.js` (117 API functions: exact method/URL/headers/body, pinned) and `backend/test/test_jobs_characterization.py`. Bug found → **B-037** (English month names in ru/es emails), pinned, not fixed
- [x] API contract: `backend/test/contract_plugin.py` (opt-in `API_CONTRACT=record|check`) records every response of the full suite per route × status: JSON shape, headers (values for security/caching headers), cookie flags, error codes → `test/contract/api-contract.json` (214 routes). OpenAPI document pinned byte for byte (`test/contract/openapi.json`). Proven: injected key/header/route changes are reported and fail the run
- [x] Visual baseline: already exists (`npm run test:visual`, en/ru/es/en-XA × 375/1280 × light/dark, 1 % pixel tolerance) → `VISUAL=1`. Re-run blocked by Docker disk (see resume notes)
- [x] i18n: `i18n:check` (keys used ↔ catalogues), screenshots per language, and the component tests that assert on rendered text; a separate per-screen string dump would duplicate these: N/A
- [x] Emails: existing `test_email_templates.py` snapshots (all templates × en/ru/es) + `email-templates check`; push isn't built (I-15.10): N/A
- [x] Jobs: catalogue (37 actors: queue, retries, time limit) + periodic schedule; pipelines on a seeded 3-user DB with a frozen clock (schedule sync → routing → Sunday/Monday dispatch → per-user jobs → emails, inbox, reports, next runs); retention warn/delete → `test/snapshots/jobs/`
- [x] Perf: bundle budgets (`npm run build` postbuild gate) + CS-01 baseline (initial JS 180 KB, suites 136 s / 33 s). Endpoint p95 on a laptop with mongomock is noise: N/A, compare suite runtime and budgets instead
- [x] `make verify-no-change` (≈ 6 min; `VISUAL=1`, `E2E=1` add the Docker suites); `make verify-baseline` re-records after a reviewed diff. Documented in the Makefile header and README

## Method & tools

pytest + coverage, Jest/RTL, Playwright screenshots, schemathesis/recorded fixtures

## Outputs

- `make verify-no-change`
- Baseline snapshots committed with the tests

## Items

| ID | Item | Priority | Risk | Status |
|----|------|----------|------|--------|
| — | Safety-net task: no SI items (one bug filed: B-037) | | | |

## Summary

`make verify-no-change` is the gate for every SI item. It runs, against committed baselines: ruff; the backend suite with the API contract check (214 routes × statuses); the suite again on the legacy paths; email template + snapshot checks; the OpenAPI document byte for byte; job catalogue and seeded pipeline snapshots; SPA lint, types, 1273 tests including the 117-function request snapshot; i18n keys, contrast, and the CSS/font/JS budgets. Optional: `VISUAL=1` (screenshots), `E2E=1`.

Two commits: 0336131 fixes a flaky test the net exposed (a random hex id containing "bad"), c93456e adds the net. No production code touched. B-037 filed. Left: one confirming run of the visual suite once Docker has disk space.

## Acceptance criteria

- [x] No functional change: only tests and the Makefile changed; `make verify-no-change` green
- [x] Every candidate is an SI item (done, scheduled or dropped with reason): none; the one bug is B-037
- [x] Area metrics not worse than baseline on any axis (backend suite +3 tests, ~+1 s)
