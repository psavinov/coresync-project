# BR-16 · Legal minimum for the beta

| Field | Value |
|-------|-------|
| **ID** | BR-16 |
| **Type** | Readiness |
| **Status** | 🟨 In progress |
| **Phase** | P3 · Legal & safety |
| **Estimate** | 0.5 d + legal |
| **Depends on** | — |
| **Related tasks** | plan 13 §13.1, SR-23 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Beta-Readiness/sync-beta.py`.

- [x] 1. Scope confirmed (what exists today, what's missing)
- [x] 2. Checklist walked (every item ticked or N/A with a reason)
- [x] 3. Gaps filed as `Items/BI-NNN-*.md` and listed below
- [ ] 4. All Blocker and Must items closed (or accepted with a reason)
- [ ] 5. Summary and outputs saved, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- BI-016 filed and implemented: entity identity from `src/legal/entity.json` (placeholders until the owner fills in the real company).
- Beta terms written. Still for the owner and a lawyer: review privacy policy and terms under Spanish/EU law, sign DPAs with the processors actually used (hosting, email relay, Stripe only if billing is turned on), recheck the cookie notice against the deployed site.

## Objective

Testers' data is processed lawfully, and the beta's terms are clear.

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [ ] Privacy policy and terms reviewed under Spanish/EU law
- [x] Beta terms: "as is", feedback licence, possible confidentiality, data may be reset (say whether it will) — _terms §"Private beta" in en/es/ru (commit 14fc629): free, as-is within consumer law, **no data reset**, feedback may be used, invite codes not to be posted; no confidentiality duty (friends and family). Terms version stays YYYY-MM (decision: no one outside the team has accepted it yet)_
- [ ] DPAs signed with every processor actually used
- [ ] Cookie/storage notice matches reality (SR-22)

## Outputs

- Items filed

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| [BI-016](Items/BI-016-legal-entity-identity.md) | Legal entity (name, address, tax id) in legal pages and emails, from one config | Must | 🟨 In progress |

## Summary

_Written at step 5._

## Acceptance criteria

- [ ] Every gap is a BI item with a priority
- [ ] No open Blocker items from this task
