# SR-02 · Threat model refresh (STRIDE + LINDDUN)

| Field | Value |
|-------|-------|
| **ID** | SR-02 |
| **Type** | Review |
| **Status** | ✅ Done |
| **Phase** | P0 · Prep & baseline |
| **Estimate** | 0.5 d |
| **Depends on** | SR-01 |
| **Standards** | STRIDE, LINDDUN (privacy), ASVS V15.1 |
| **Related tasks** | I-13.14 |
| **Owner** | Claude (review pass) |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Scope confirmed: code paths, routes and data listed
- [x] 2. Review checklist walked (every item ticked or marked N/A with a reason)
- [x] 3. Suspected issues verified (PoC, test or config evidence)
- [x] 4. Findings filed as `Findings/SF-NNN-*.md` and listed below
- [x] 5. Summary written, outputs saved, review marked ✅

### Resume notes

- Done. Model refreshed in place in `docs/security/threat-model.md` (sections 4–7 added; scope table, A16 and gaps updated).

## Objective

The I-13.14 model covered auth, social and billing. Since then AI coach, analytics/flags, mobile API, inbound email and passkeys shipped. Refresh it and add a privacy (LINDDUN) pass so later reviews target the riskiest paths.

## Scope

**In:**

- Attacker profiles: anonymous internet user, registered user, malicious matched user, compromised staff account, malicious dependency, curious operator/insider, AI-prompt attacker
- STRIDE per trust boundary from SR-01; LINDDUN per personal-data flow

**Out:** Physical and hosting-provider internals

## Review checklist

- [x] Re-read the I-13.14 model; list features added since and their new boundaries → scope table + §4 intro: social (built), AI coach, analytics/flags/experiments, mobile token endpoint, devices, passkeys, webhooks, calendar feed, data import, support inbox, object storage; boundaries: native apps, calendar clients, webhook targets, inbound mail, staff tools, operators ↔ logs
- [x] STRIDE each boundary; LINDDUN (linkability, identifiability, non-repudiation, detectability, disclosure, unawareness, non-compliance) each data flow → §4 N1–N14 (STRIDE), §5 P1–P9 (LINDDUN)
- [x] Rank threats by likelihood × impact; mark the top 10 abuse cases → §6
- [x] Map each top threat to the review task(s) that must cover it → §6 "Review(s)" column
- [x] Record assumptions (e.g. internal network trusted?) for SR-19 to confirm → §7 (7 assumptions; the local compose publishes Mongo/Redis/MinIO/Grafana on all interfaces → SR-19)

## Method & tools

diagram (Mermaid/whiteboard), I-13.14 doc

## Outputs

- Updated threat model doc: [`docs/security/threat-model.md`](../../docs/security/threat-model.md) §4–§7
- Top-10 abuse cases list feeding SR-04…SR-23: threat model §6

## Findings

| ID | Finding | Severity | Status |
|----|---------|----------|--------|
| [SF-001](Findings/SF-001-access-logs-raw-paths-url-tokens.md) | Raw access logs (threat P3/N5) | Medium | ⬜ Open |
| — | No new finding of its own; N7 (spoofed support mail) and N6 (webhook DNS rebinding) are hypotheses for SR-14/SR-07 until verified | | |

## Summary

**Covered:** every feature shipped after the sign-off, STRIDE per new boundary, a first LINDDUN pass over the
personal-data flows from SR-01, a ranked top-10 with owners, and assumptions for SR-19.

**Solid:** identity controls for the new login paths (token endpoint, passkeys, TOTP) are designed in; staff tools all
go through one gate with audit (A16 now ✅).

**Open questions fed forward:** spoofed inbound support mail (N7 → SR-14), webhook SSRF via DNS rebinding/redirects
(N6 → SR-07), raw logs (SF-001), import files (N8 → SR-15), match-card re-identification (P2 → SR-12), RoPA (P9 → E-13.05).
The model should be signed off again by the founders (doc says "refreshed", not "signed off").

## Acceptance criteria

- [x] Every checklist item is ticked or N/A with a reason
- [x] Every confirmed issue has an SF file; no finding lives only in notes
- [x] Outputs saved and linked above
