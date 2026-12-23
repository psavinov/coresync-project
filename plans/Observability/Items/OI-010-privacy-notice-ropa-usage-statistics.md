# OI-010 · Privacy notice sentence and RoPA entry for aggregate usage statistics

| Field | Value |
|-------|-------|
| **ID** | OI-010 |
| **Type** | Observability item |
| **Status** | ⬜ Open |
| **Priority** | Must |
| **Area** | Privacy |
| **Found in** | OB-10 |
| **Related tasks** | OB-10, OB-11, OB-12, OI-006, SF-035, E-13.05 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Deferred (with reason). Tick each step when it's finished and merged locally; then run `python3 plans/Observability/sync-observability.py`.

- [x] 1. Gap confirmed (evidence: what's missing or failing)
- [ ] 2. Done (code, config, document or decision) — _wording approved; not yet in the policy or the RoPA_
- [ ] 3. Verified on the monitoring stack (test, query or dashboard check)
- [ ] 4. Docs/plans updated, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- The privacy policy is in the repository now (SF-039), but it doesn't mention these usage totals yet.
- RoPA entry drafted in `docs/privacy/business-metrics.md` §7. The owner approved the wording. Still to do: (a) put the sentence in `frontend/coresync/src/legal/pages.js` with the next policy version. That means bumping `LEGAL_VERSIONS` and `auth/consents.py` `CONSENT_VERSIONS`, which re-prompts every user (ReConsent), so it ships with a planned policy release, not on its own. (b) Copy the entry into `docs/compliance/ropa.md` when E-13.05 creates it. Both are needed before the OB-11 counters reach production.

## Gap

The OB-11 counters and the OB-12 gauges count all users' activity as totals on the basis of legitimate interest (OB-10 §7). Users must be told, and Art. 30 needs a record. The repo has no RoPA yet (SF-035), and the privacy policy isn't in the repo (`docs/ai/README.md`).

## Proposal

1. Privacy notice, "Usage statistics": "We count how often features are used and how the service performs, as totals that can't be linked to you, to keep the service running and to improve it. These totals don't depend on your analytics choice. Analytics consent decides only whether your own activity is included in pseudonymous product analytics."
2. Copy the RoPA entry from `docs/privacy/business-metrics.md` §7 into `docs/compliance/ropa.md` when E-13.05 creates it.
3. Both must be in place before the OB-11 counters reach production.

## Decision (only for ⚪ Deferred)

—

## Acceptance criteria

- [ ] Privacy notice updated (owner / legal sign-off)
- [ ] RoPA has the "Operational and usage statistics" entry
