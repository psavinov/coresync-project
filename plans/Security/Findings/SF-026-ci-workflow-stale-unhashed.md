# SF-026 · Committed CI workflow is weaker than make check: unhashed installs, tag-pinned actions, default token, no security gate

| Field | Value |
|-------|-------|
| **ID** | SF-026 |
| **Type** | Security finding |
| **Status** | ✅ Fixed |
| **Severity** | Low |
| **Fix now** | Yes: workflow file in the repo (dormant until a remote exists) |
| **Area** | Ops · supply chain / CI |
| **Found in** | SR-18 (config review) |
| **Reference** | ASVS V15.2.4, SLSA L2, OpenSSF Scorecard (Pinned-Dependencies, Token-Permissions) |
| **Related tasks** | SR-18, I-12.16, plan 12 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Fixed · ⚪ Accepted (risk accepted / false positive, with rationale below). Tick each step when it's finished and merged locally; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Confirmed (PoC / failing test / config evidence)
- [x] 2. Fix (or decision recorded for ⚪)
- [x] 3. Regression test
- [x] 4. Retested, docs/plans updated (ASVS sheet, RoPA, threat model as relevant), finding closed

### Resume notes

- **Fixed** — commit 0afd601: `.github/workflows/ci.yml` rewritten: `make install` (hashed locks, `npm ci`) + `make check` (lockfiles, backend, frontend, security incl. gitleaks/pip-audit/Bandit/npm audit, budgets), actions pinned by commit SHA, `permissions: contents: read`, no persisted credentials, Node 24. Dormant until the repo has a remote; image scan stays a release step (`make image-scan`). Not executed on a runner (no remote).
- Decision (owner, REPORT.md §3): Fix.
- Dormant today (repo has no remote, so `.github/workflows/ci.yml` never runs). Fix before the repo is pushed to a forge.

## Description

`.github/workflows/ci.yml` installs `pip install -r requirements-dev.txt` (top-level pins only, no `--require-hashes`), uses `actions/*@v4/@v5` by tag, has no `permissions:` block, runs Node 20 (images use 24), and skips `make lockfiles`/`security` (gitleaks, pip-audit, Bandit, npm audit) and the image scan.

## Impact

Once pushed, CI would build from unverified transitive packages and third-party action tags that can be moved; the default `GITHUB_TOKEN` may be read-write; a green CI wouldn't mean what `make check` means. Low today (not running).

## Steps to reproduce / evidence

`.github/workflows/ci.yml`; `git remote -v` → empty; Makefile `install`/`check` use the hashed locks.

## Expected

CI runs `make check` (or the same commands) from the hashed locks, actions pinned by full SHA, `permissions: contents: read`, no secrets for PR builds.

## Analysis

Replace the job bodies with `make install && make check`; pin `actions/checkout`, `setup-python`, `setup-node` to SHAs (Dependabot can bump them); top-level `permissions: {contents: read}`; Node version from `.nvmrc`/Dockerfile.

## Acceptance criteria

- [x] Workflow installs with `--require-hashes` / `npm ci` and runs the security target
- [x] Actions pinned by SHA; token read-only
