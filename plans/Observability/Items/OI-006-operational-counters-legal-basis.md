# OI-006 · Legal basis for counting operational events regardless of analytics consent

| Field | Value |
|-------|-------|
| **ID** | OI-006 |
| **Type** | Observability item |
| **Status** | ✅ Done |
| **Priority** | Must |
| **Area** | Privacy |
| **Found in** | OB-10 |
| **Related tasks** | OB-10, BR-04, SR-19 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Deferred (with reason). Tick each step when it's finished and merged locally; then run `python3 plans/Observability/sync-observability.py`.

- [x] 1. Gap confirmed (evidence: what's missing or failing)
- [x] 2. Done (code, config, document or decision)
- [x] 3. Verified on the monitoring stack (test, query or dashboard check) — _N/A: a decision; OB-11's test "counting works with analytics consent off" applies it_
- [x] 4. Docs/plans updated, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- (OB-10): proposed decision is Art. 6(1)(f) legitimate interest, with the balancing test in `docs/privacy/business-metrics.md` §7. The same precedent already exists: actorless analytics events of non-consenting users count in the totals. ePrivacy Art. 5(3) doesn't apply (nothing is read from the device). The counters never feed profiles, experiments or `events`. **: the owner approved legitimate interest.** The notice and RoPA wording are OI-010.

## Gap

`metrics_daily` counts only consenting users, while OB-11's live counters count sign-ups, check-ins and similar events for everyone. These are anonymous aggregates, but the basis must be written down before shipping.

## Proposal

Document as legitimate-interest operational statistics (no per-user data, no profiling, no export), add the line to the RoPA and the privacy notice if required; if the owner prefers, count only consenting users (numbers will differ from sign-up totals). Needs review in OB-10.

## Decision (only for ⚪ Deferred)

—

## Acceptance criteria

- [x] Decision recorded and the linked task updated — _approved; `docs/privacy/business-metrics.md` §7; OB-11 counts regardless of consent_
