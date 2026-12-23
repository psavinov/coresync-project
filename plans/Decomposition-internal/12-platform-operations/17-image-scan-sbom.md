# I-12.17 · Image scan and SBOM locally (Trivy, syft)

| Field | Value |
|-------|-------|
| **ID** | I-12.17 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-12.01 |
| **Source** | [`12-platform-operations.md`](../../12-platform-operations.md) §12.2 Build |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `make image-scan`: Trivy (Docker) on api/frontend images, fail on critical
- [x] 2. syft SBOM output per image
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `make image-scan` → `scripts/image-scan.sh`: builds `coresync-api` + `coresync-web` (SKIP_BUILD=1 to skip, IMAGES=… for a subset), Trivy `aquasec/trivy:0.77.0` (DB cached in the `coresync-trivy-cache` volume) writes `<image>-trivy.txt/.json` (all severities), syft `anchore/syft:v1.57.2` writes `<image>.spdx.json` + `.cdx.json`, all in `build/security/`. Gate: fixable CRITICAL → exit 1; accepted CVEs go in `.trivyignore` with a reason (empty now). Not part of `make check` (needs Docker, ~1 min with a warm cache).
- First run found 5 fixable CRITICALs in the web image (nginx 1.30.6 stable ×4, brotli). Fix: runtime base `nginxinc/nginx-unprivileged:1.31-alpine` (mainline) + `apk upgrade` → **0 known vulnerabilities**. API image: `apt-get upgrade` and pip removed from the runtime (12 pip findings) → 0 CRITICAL, 0 in Python packages; ~230 Debian findings remain, all without an upstream fix (affected / fix_deferred). Full E2E (12/12) passes on the new images.
- Next: wire `make image-scan` into CI when it exists; attach the SBOMs to each release.

## Value

Vulnerable base images or packages are found before they ship, and every build has a bill of materials.

## Acceptance criteria

- [x] Reports generated in `build/` (`build/security/`, git-ignored)

