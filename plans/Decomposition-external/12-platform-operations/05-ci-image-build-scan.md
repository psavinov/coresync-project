# E-12.05 · CI: image build, Trivy scan, SBOM, registry push

| Field | Value |
|-------|-------|
| **ID** | E-12.05 |
| **Type** | Technical |
| **Status** | ⬜ Not started |
| **Estimate** | 0.5 d |
| **Depends on** | E-12.04, I-12.17 |
| **Source** | [`12-platform-operations.md`](../../12-platform-operations.md) §12.2 Build |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [ ] 1. Build api/events/worker/frontend images; Trivy; syft SBOM artifact; push to the platform registry
- [ ] 2. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- —

## Value

Every merge produces scanned, versioned images ready to deploy.

## Acceptance criteria

- [ ] Critical CVEs fail the build

