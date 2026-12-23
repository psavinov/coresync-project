# SR-18 · Supply chain and build pipeline

| Field | Value |
|-------|-------|
| **ID** | SR-18 |
| **Type** | Review |
| **Status** | ✅ Done |
| **Phase** | P4 · Platform & operations |
| **Estimate** | 0.5 d |
| **Depends on** | SR-03 |
| **Standards** | ASVS V15.2, SLSA L1–L2, OpenSSF Scorecard |
| **Related tasks** | plan 12 |
| **Owner** | Claude (review pass) |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Scope confirmed: code paths, routes and data listed
- [x] 2. Review checklist walked (every item ticked or marked N/A with a reason)
- [x] 3. Suspected issues verified (PoC, test or config evidence)
- [x] 4. Findings filed as `Findings/SF-NNN-*.md` and listed below
- [x] 5. Summary written, outputs saved, review marked ✅

### Resume notes

- **Update:** "open" below means at the time of this review. Now: fixed: SF-006, SF-026, SF-027.
- Done. SF-026, SF-027 open; SF-006 (dev toolchain advisories) still the open audit item.

## Objective

What we build and ship is exactly what we reviewed, from dependencies we trust.

## Scope

**In:**

- Python/JS lockfiles, base images, build scripts, Makefile, any CI config, release process, SBOM

**Out:** see README rules of engagement.

## Review checklist

- [x] Lockfiles enforced → Python: `requirements*.lock` with hashes, Docker and `make install` use `--require-hashes`, `make lockfiles` checks pins and lock parity; JS: `npm ci` in Docker and Makefile. Install-time scripts: only `esbuild` and `@parcel/watcher` (well-known native binaries). **CI workflow installs without hashes → SF-026**
- [x] Audit results triaged → SR-03: pip-audit 0; prod npm: react-router allowlisted with review date; dev npm → SF-006. No typosquat-looking names in the top-level manifests; unmaintained check: nothing flagged beyond SF-006
- [x] Base images → slim/alpine/nginx-unprivileged, rebuilt with `apt/apk upgrade`, pip removed from runtime; **pinned by tag, not digest → SF-027** (scanner/tool images Trivy, syft, oasdiff are pinned)
- [x] SBOM + Trivy gate → `make image-scan`: SPDX + CycloneDX per image (syft), fails on fixable CRITICAL; not in `make check` and must run per release (deploy runbook)
- [x] CI → repo has no remote, `.github/workflows/ci.yml` is dormant; as written it uses tag-pinned actions, no `permissions:` block, Node 20, no security target → **SF-026**. No secrets referenced
- [x] Update policy → no Dependabot/Renovate config and no written SLA (ASVS V15.1.1 🟨) → **SF-027**

## Method & tools

pip-audit, npm audit, Trivy, syft

## Outputs

- Findings filed: SF-026, SF-027 (SF-006 from SR-03 still open)

## Findings

| ID | Finding | Severity | Status |
|----|---------|----------|--------|
| [SF-026](Findings/SF-026-ci-workflow-stale-unhashed.md) | Committed CI workflow weaker than make check (unhashed, tag-pinned, default token) | Low | ⬜ Open |
| [SF-027](Findings/SF-027-base-images-unpinned-no-update-policy.md) | Images pulled by mutable tag; no dependency-update policy | Low | ⬜ Open |

## Summary

**Covered:** Python/JS lockfile enforcement, install scripts, base images, image scan + SBOM tooling, the dormant
CI workflow, update policy.

**Solid:** hashed Python locks enforced everywhere the Makefile/Docker install; `npm ci`; SBOM + CVE gate script;
pinned scanner images; minimal runtime images without pip.

**Open:** SF-026 (matters once the repo is pushed), SF-027 (digests + update SLA), SF-006.

## Acceptance criteria

- [x] Every checklist item is ticked or N/A with a reason
- [x] Every confirmed issue has an SF file; no finding lives only in notes
- [x] Outputs saved and linked above
