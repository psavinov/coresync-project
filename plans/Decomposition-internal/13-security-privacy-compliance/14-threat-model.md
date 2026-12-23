# I-13.14 · Threat model (STRIDE) for auth, social and billing

| Field | Value |
|-------|-------|
| **ID** | I-13.14 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | — |
| **Source** | [`13-security-privacy-compliance.md`](../../13-security-privacy-compliance.md) §13.4 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `docs/security/threat-model.md` with data-flow diagrams and STRIDE tables
- [x] 2. Issues created for gaps
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- `docs/security/threat-model.md` — assets, trust boundaries, data-flow + auth sequence diagrams (Mermaid), STRIDE tables: auth & sessions A1–A22 from the code (controls cite files), social S1–S10 and billing B1–B8 from plans 06/10 (controls mapped to the tasks that must ship them), gap table.
- Issues for gaps (local tracker = `Bugs/`): **B-017** unverified `ADMIN_EMAILS` address became staff — **fixed** (0c67956); **B-018** email change switches at once, old address never told (S2); **B-019** no per-account login throttle (S3); **B-020** forged DSN/ARF trusted by recipient address (S3). Already-planned gaps referenced: I-13.06/I-07.08 re-auth, I-13.04/05 MFA, I-07.10 admin audit, I-13.03 CSP reports.
- **Open:** review by both founders (acceptance criterion) — then mark ✅. Feed into I-13.15 (ASVS).
- (batch 9): both founders signed off the threat model (`docs/security/threat-model.md` status updated). Closed.

## Value

Security risks are written down and turned into concrete issues before features ship.

## Acceptance criteria

- [x] Reviewed by both founders

