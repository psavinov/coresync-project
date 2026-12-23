# SF-006 · Dev toolchain carries critical/high advisories (vitest, vite, tinypool, cross-spawn)

| Field | Value |
|-------|-------|
| **ID** | SF-006 |
| **Type** | Security finding |
| **Status** | ✅ Fixed |
| **Severity** | Low |
| **Fix now** | Yes: dev-dependency upgrades, verified by the frontend test/build |
| **Area** | Frontend · build / Ops · supply chain |
| **Found in** | SR-03 (npm audit) |
| **Reference** | ASVS V15.2.1, CWE-1395 |
| **Related tasks** | SR-03, SR-18, I-12.16 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Fixed · ⚪ Accepted (risk accepted / false positive, with rationale below). Tick each step when it's finished and merged locally; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Confirmed (PoC / failing test / config evidence)
- [x] 2. Fix (or decision recorded for ⚪)
- [x] 3. Regression test
- [x] 4. Retested, docs/plans updated (ASVS sheet, RoPA, threat model as relevant), finding closed

### Resume notes

- **Fixed** — commit af7366d: dev toolchain upgraded: vite 5→7.3, vitest/coverage-v8 2→5.1, plugin-react 4→5; `npm audit fix` cleared cross-spawn. `npm audit`: 0 critical; the 1 remaining high is `react-router` 6 (**production** dependency, already in `audit-allowlist.json`, needs the router 7 migration, out of scope here). Email templates: mjml is already at latest 5.4.1; the 33 moderates are upstream (js-beautify/glob/minimatch), none critical/high. Frontend gate green (lint, types, i18n, 1283 tests, build/budgets); one characterization snapshot re-recorded (vitest 3+ `mockReset` keeps the factory implementation, so the passkey `credential` argument now appears).
- Decision (owner, REPORT.md §3): Fix.
- Fixes are major upgrades (vitest 2→3+, vite 5→6+, mjml 4→5) that can change test/build behaviour → separate chore, not done here.

## Description

`npm audit` (all deps) in `frontend/coresync`: 4 critical, 2 high, 19 moderate, all in dev dependencies — vitest /
@vitest/coverage-v8 / @vitest/mocker / tinypool (RCE or file read when the Vitest API/UI server is reachable), vite and
esbuild (dev server readable by any website), cross-spawn (Windows only), eslint chain. `backend/email-templates`: 33
moderate (mjml → js-beautify → glob/minimatch). `make security` audits production deps only (`--omit=dev`), so these
never fail the gate.

## Impact

Developer machines: a malicious website visited while `npm run dev` / vitest UI runs could read source files or run
code. Not shipped to users. Low.

## Steps to reproduce / evidence

`scans/baseline/npm-audit.json`, `npm-audit-email-templates.json`.

## Expected

No critical/high advisories in dev deps, or documented allowlist entries with review dates like the prod allowlist.

## Analysis

Upgrade vitest/@vitest/* to the fixed major, vite to the fixed release, mjml to 5.x; run the frontend gate and visual
tests. Consider `npm audit --audit-level=high` (all deps) as a non-blocking report in `make security`.

## Acceptance criteria

- [x] `npm audit` shows no critical/high in dev dependencies of either package (the one remaining high, `react-router` 6, is a production dependency on `audit-allowlist.json`)
