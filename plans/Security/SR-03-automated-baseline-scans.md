# SR-03 · Automated baseline: SAST, secrets, dependencies, images, DAST baseline

| Field | Value |
|-------|-------|
| **ID** | SR-03 |
| **Type** | Review |
| **Status** | ✅ Done |
| **Phase** | P0 · Prep & baseline |
| **Estimate** | 0.5 d |
| **Depends on** | — |
| **Standards** | ASVS V15.2 (dependencies), V13.3 (secrets) |
| **Related tasks** | I-13.16, plan 12 |
| **Owner** | Claude (review pass) |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Scope confirmed: code paths, routes and data listed
- [x] 2. Review checklist walked (every item ticked or marked N/A with a reason)
- [x] 3. Suspected issues verified (PoC, test or config evidence)
- [x] 4. Findings filed as `Findings/SF-NNN-*.md` and listed below
- [x] 5. Summary written, outputs saved, review marked ✅

### Resume notes

- Done. All scanners run via the backend venv or Docker images; see `scans/baseline/SUMMARY.md`.

## Objective

Get the cheap, broad signal first so the manual reviews start from a triaged list rather than rediscovering tool-findable issues.

## Scope

**In:**

- Backend (Python): Bandit, Semgrep (p/python, p/flask, p/jwt, p/secrets), pip-audit
- Frontend (JS): Semgrep (p/javascript, p/react), eslint-plugin-security, npm audit
- Secrets over full git history: gitleaks (or trufflehog)
- Containers/IaC: Trivy image + config scans, hadolint, docker-compose misconfig
- DAST baseline: OWASP ZAP baseline against the local stack (I-13.16 setup)

**Out:** Paid scanners/SaaS (only with the owner's consent)

## Review checklist

- [x] Run every scanner locally; save raw output under `Security/scans/<date>/` (redact secrets) → `scans/baseline/` (Bandit, pip-audit ×2, npm audit ×2, Semgrep, gitleaks, Trivy config + 5 images, hadolint, ZAP baseline web + API)
- [x] Triage: true positive → finding (SF), false positive → note why, duplicate → link → SUMMARY "Triage" table; 1 new finding (SF-006), react-router linked to the existing allowlist entry, all Semgrep/Bandit hits FP with reasons
- [x] Secret scan: any hit in history counts as exposed → rotate, even if removed later → gitleaks: 0 hits over 340 commits
- [x] Record tool versions and rule sets so the run is repeatable in SR-25 retest → SUMMARY "Tools and versions"
- [x] Propose which checks become permanent `make` / pre-commit targets → SUMMARY "Proposed permanent checks"

## Method & tools

Bandit, Semgrep CE, pip-audit, npm audit, gitleaks, Trivy, hadolint, ZAP (all Docker/open source)

## Outputs

- Triaged scan summary: [`scans/baseline/SUMMARY.md`](scans/baseline/SUMMARY.md)
- Findings filed: SF-006

## Findings

| ID | Finding | Severity | Status |
|----|---------|----------|--------|
| [SF-006](Findings/SF-006-dev-toolchain-advisories.md) | Dev toolchain critical/high advisories (vitest, vite, tinypool, cross-spawn; mjml moderate) | Low | ⬜ Open |

## Summary

**Covered:** SAST (Bandit, Semgrep), dependencies (pip-audit, npm audit all deps), secrets over full history
(gitleaks), containers and IaC (Trivy, hadolint), DAST baseline (ZAP passive on web + API).

**Solid:** no secrets in history, no Python dependency advisories, production npm deps clean except the known
allowlisted react-router item, ZAP baseline 0 failures, Semgrep/Bandit produce only false positives.

**Left:** dev-dependency advisories (SF-006); local api/worker images are stale (glibc HIGH fixed upstream; rebuild);
docker-compose itself isn't covered by Trivy config → manual check in SR-19; ZAP active/authenticated scan belongs to SR-24.

## Acceptance criteria

- [x] Every checklist item is ticked or N/A with a reason
- [x] Every confirmed issue has an SF file; no finding lives only in notes
- [x] Outputs saved and linked above
