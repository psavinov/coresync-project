# Metrics scope (CS-01)

Re-run: `TOOLS=<tool folder> plans/Simplification/metrics/collect.sh baseline|after` (bootstrap in the script header; `SKIP_SUITES=1` skips the two suite timings). Tools stay outside the repo, so no project dependency changes.

**Measured (hand-written code):** `backend/src` (Python), `backend/test`, `frontend/coresync/src` (JS, CSS), its `__tests__` + `test-utils`, `frontend/coresync/e2e`, `scripts/` + `frontend/coresync/scripts/`.

**Excluded, with reason:**

| Path | Why |
|---|---|
| `backend/src/migrations/` | historical, never edited after release |
| `backend/src/email_delivery/compiled/`, `backend/test/snapshots/`, `backend/test/contract/` | generated (contract: CS-02 recorded API/OpenAPI baselines, excluded since CS-19) |
| `backend/src/data/` | data lists (disposable domains, 10k lines) |
| `backend/src/frontend/` | server-rendered admin assets (CSS) |
| `frontend/coresync/src/util/api/schema.d.ts` | generated from OpenAPI (`make api-types`) |
| `frontend/coresync/src/locales/` | translation catalogues (CS-15 measures them separately) |
| `docs/api/openapi.snapshot.json`, `package-lock.json` files | generated |
| `content/` | suggestion catalogue YAML (94k lines, data) |
| `frontend/vgf/` | vendored HTML template (Bootstrap/Boxicons, ~95k lines), **referenced by nothing**: candidate for CS-04 |

**Known false positives (to verify in CS-04, not real dead code):**

- knip doesn't see `React.lazy` routes and CSS/SCSS imports: `routes/CanvasRoute.js`, `routes/Landing.js`, `routes/Accessibility.js`, `bootstrap` and `@fontsource-variable/inter` show as unused. Needs a `knip` config (entry = `src/index.js` + lazy routes) before its numbers mean anything.
- vulture flags framework hooks (gunicorn `server` args, Flask route functions, dramatiq actors, pytest fixtures): only the 100 % and unused-import lines are cheap; the rest need a whitelist.

**Notes on the numbers:**

- The two largest JS chunks (`dist-*.js`, 601 KB + 220 KB gzip) are the zxcvbn password dictionaries, lazy-loaded on the password fields only; not in the initial JS (180 KB). Not a simplification target.
- Backend "packages in one top-level cycle: 18" counts package-level edges (`util` ↔ `db` …); the module-level eager cycle is only `ai.weekly` ↔ `report.weekly`. 210 function-level imports exist, many to dodge cycles: CS-06 material.
