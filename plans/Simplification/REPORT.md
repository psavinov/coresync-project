# Code simplification: report (CS-19)

**Closed:** · **Range:** `c93456e` (safety net in place, CS-02) → `07b6528` · **Metrics:** [`metrics/baseline/SUMMARY.md`](metrics/baseline/SUMMARY.md) (835b70b) → [`metrics/after/SUMMARY.md`](metrics/after/SUMMARY.md) (07b6528)

## Verdict

Nobody using the app, its API or its integrations should see any difference. Everything in `make verify-no-change`
is green on the final commit:

- backend suite, plus the API contract replay on the new and old paths
- email snapshots and the OpenAPI document
- API types, lint and typecheck
- 1275 vitest tests, including the SPA request snapshot
- the i18n and contrast checks, and the build budget

No snapshot or baseline was re-recorded. The Docker suites and a load test were compared directly before (`c93456e`)
and after (`d466a6c`/HEAD), on the same stack:

| Check | Before | After | Result |
|---|---|---|---|
| Visual screenshots (24 runs: en/ru/es × 375/1280 × light/dark) | recorded fresh on `c93456e` | compared against them | 18 identical; the same 6 fail on both (375 px login click blocked, B-038); **0 pixel diffs** |
| E2E (14 tests) | 3 passed, 11 failed | 3 passed, 11 failed | the same tests fail with identical errors (cookie banner, B-038/B-039); the axe output hashes match |
| k6, 200 req/s for 60 s, p95 canvas / today / report / refresh / login (ms) | 9.8 / 7.8 / 14.0 / 8.1 / 260 | 8.9 / 6.5 / 12.2 / 7.3 / 253 | not worse (0 % failed both) |

The committed visual baselines (`e2e/visual/__screenshots__`, I-09.23) and the E2E tests were already
failing against the pre-plan code. The landing page changed after the baselines were recorded, and the cookie banner
(SF-039) blocks dialog buttons. Both are filed as bugs (B-038, B-039), not fixed here.

## What got simpler

| Metric | Baseline | After | Δ |
|---|--:|--:|--:|
| Backend src code LOC (296 → 297 files) | 21 448 | 21 400 | −48 |
| Frontend src code LOC (275 → 279 files) | 21 794 | 21 693 | −101 |
| Vendored/dead files removed (`frontend/vgf`, hooks) | | | −110 files, ~95k lines not counted above |
| Backend functions CC > 10 (> 20) | 124 (18) | 122 (17) | −2 (−1) |
| Frontend functions complexity > 10 (> 20) | 37 (9) | 37 (9) | 0 |
| Backend duplication (jscpd ≥ 60 tokens) | 6 clones · 46 lines · 0.17 % | 2 · 15 · 0.06 % | −4 clones |
| Frontend duplication | 14 clones · 137 lines · 0.72 % | 9 · 85 · 0.45 % | −5 clones |
| Test duplication (backend / frontend) | 1 · 15 clones | 1 · 15 clones | 0 |
| Frontend import cycles | 2 | 0 | −2 |
| Backend module cycles (tool) | 1 | 1 | 0 (an artefact of the tool; 0 real, CS-06) |
| knip unused files / exports / deps | 12 / 22 / 4 | 10 / 6 / 3 | −2 / −16 / −1 (the rest are known false positives) |
| vulture candidates | 418 | 413 | −5 (framework hooks) |
| Typed API modules | 5 of 19 | 19 of 19 | +14 |
| Convention variants closed (CONVENTIONS.md) | | | JSON dumps 9→1, `now` helpers 6→1, raw `fetch` outside transport 1→0, date modules 2→1, API styles 2→1 |
| Initial JS / all JS / CSS (gzip) | 180.2 / 1248.5 / 34.6 KB | 180.0 / 1247.5 / 34.6 KB | ≤ |
| Backend suite | 135.9 s, 2075 tests | 128.9 s, 2094 tests | faster, +19 tests |
| Frontend suite | 33.4 s, 1156 tests | 25.1 s, 1275 tests | faster, +119 tests |

Test LOC went up on purpose: backend 15 402 → 15 733 and frontend 10 667 → 10 744. The added code is
characterization tests and the contract plugin. The recorded contract baselines (`backend/test/contract/`) are
generated, so they are excluded from the count from CS-19 on (SCOPE.md). The tracked e2e and scripts code is
unchanged since the baseline. Their baseline counts included git-ignored run artefacts, so `collect.sh` now excludes
those.

## Items

42 items: **28 done** and **14 dropped**, each with its reason in the item file. None is left open.

- **Remove:** SI-001 `frontend/vgf`, SI-002 hooks, SI-003 exports, SI-004 backend symbols, SI-005 `usehooks`,
  SI-007 CSS, SI-008 i18n keys.
- **Merge or extract:**
  - SI-010 bus fixture, SI-014 `dumps`, SI-015 `utcnow`, SI-016 queue inspector, SI-019 offset page
  - SI-021 `UserFacts`, SI-022 action cascade, SI-031 Google Calendar, SI-032 overlay/error, SI-033 dates
  - SI-034 consent switch, SI-035 built page, SI-036 typed API, SI-038 canvas loader
- **Restructure or rename:** SI-009 `useTranslation('common')`, SI-017 `config._validate`, SI-018 logger names,
  SI-020 lazy imports, SI-028 import cycles.
- **Docs and guards:** SI-040 stale doc references, SI-041 complexity ceilings in lint.
- **Dropped:**
  - SI-006: pinned by the request baseline.
  - SI-011, SI-013, SI-023: look-alikes (guardrail 6).
  - SI-012, SI-037: no visual-identical path.
  - SI-024, SI-029: pure moves, deferred until a module is touched.
  - SI-025: most of the lazy imports close real cycles.
  - SI-026, SI-030: the order of branches or effects is behaviour.
  - SI-027: would change the API.
  - SI-039: effects run on mount.
  - SI-042: would add dependencies and a whitelist.

## Guards kept

- **Complexity ceilings (SI-041).** ruff `C901` is capped at 15, with `api_docs/openapi.py` exempt. eslint
  `complexity` is capped at 25, and 6 named files are capped at 50. Both run in `make check` and
  `make verify-no-change`. Lower them, never raise them.
- **`make verify-no-change`** stays as the gate for any later refactor. Re-run `metrics/collect.sh after` per
  release to watch duplication and dead code; knip, vulture and jscpd are not CI gates (SI-042).

## Left for later

- **Bugs found and not fixed (plan rule):**
  - B-037 (English month names in ru/es emails) fixed after the plan closed (ee66cd9).
  - B-038 (the cookie banner blocks dialog buttons; the E2E and visual suites failed and the baselines were stale) and
    B-039 (the banner's link was told apart by colour only) were fixed right after the plan closed (b0cb2b2, 9c94b13):
    `make e2e` 15/15 and `npm run test:visual` 24/24 on reviewed baselines.
- **P3 moves, done only when the code is touched anyway:** SI-024 legacy `controller/` package, SI-029 loose
  components.
- The i18n checker reports 101 "unused" keys, mostly false positives (array namespaces, dynamic prefixes). It would
  be worth teaching the checker about them (CS-15).
