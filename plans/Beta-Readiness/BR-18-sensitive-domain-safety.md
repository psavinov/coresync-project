# BR-18 · Sensitive-domain safety: crisis handling, AI, moderation

| Field | Value |
|-------|-------|
| **ID** | BR-18 |
| **Type** | Readiness |
| **Status** | ✅ Done |
| **Phase** | P3 · Legal & safety |
| **Estimate** | 1 d |
| **Depends on** | SR-11 |
| **Related tasks** | plans 06, 16 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Beta-Readiness/sync-beta.py`.

- [x] 1. Scope confirmed (what exists today, what's missing)
- [x] 2. Checklist walked (every item ticked or N/A with a reason)
- [x] 3. Gaps filed as `Items/BI-NNN-*.md` and listed below
- [x] 4. All Blocker and Must items closed (or accepted with a reason)
- [x] 5. Summary and outputs saved, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done.

## Objective

Users write about health, family, religion and hard moments; the product responds safely.

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] Crisis detection (self-harm, abuse) in AI coach inputs and free-text fields; respond with country-specific hotline resources (ES, RU-speaking regions, EN markets) — _AI input and output moderation (`ai/moderation.py`, I-16.03) for self-harm, eating disorders, abuse and debt crisis in all three languages, with localised resources (`ai/templates/safety.v1.json`: Find A Helpline, 024/016 Spain, 988, Samaritans, 112). Decision: free-text fields outside AI are not scanned (we don't monitor entries); instead the Help center lists the crisis lines in en/es/ru (commit e6ecdda)_
- [x] Red-team the AI coach with realistic sensitive content in en/ru/es — _eval set `ai/evals/situations.py` has crisis cases in en/ru/es and expects the resources card with no provider call (`make ai-evals`); the beta runs the in-house rules engine (`AI_PROVIDER=rules`), which only fills templates_
- [x] AI never gives medical/legal/financial directives; disclaimers where relevant — _ADVICE categories (medical, legal, financial) refuse on input and output (dosages, diagnoses, investment, legal action); terms "AI suggestions" section disclaims_
- [x] Moderation: reporting flow tested, a named person moderates, response time target — _plan 15 reporting specs; moderation runbook (`docs/runbooks/moderation.md`); the owner moderates. Community is off in wave 1, so reports only start when it opens_
- [x] Escalation path for urgent reports — _`docs/runbooks/moderation.md`: urgent reports (threats, self-harm, child at risk, intimate images, stalking) the same day: suspend, keep evidence, point the reporter to 112/911, police when required; others within 2 days (commit 9d3eefb)_

## Outputs

- Red-team log
- Crisis-resource list per country

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| — | | | |

## Summary

Safety already covered the AI coach; added the crisis lines to the Help center so people who never use AI can find them. Moderation applies once Community opens.

## Acceptance criteria

- [x] Every gap is a BI item with a priority
- [x] No open Blocker items from this task
