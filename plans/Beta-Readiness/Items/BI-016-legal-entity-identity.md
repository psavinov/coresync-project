# BI-016 · Legal entity (name, address, tax id) missing from legal pages and emails

| Field | Value |
|-------|-------|
| **ID** | BI-016 |
| **Type** | Readiness item |
| **Status** | 🟨 In progress |
| **Priority** | Must |
| **Area** | Legal · identity / Frontend · legal pages, landing / Backend · email |
| **Found in** | BR-16 |
| **Related tasks** | BR-16, BR-11, SR-23 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Deferred (after beta start, with reason). Tick each step when it's finished and merged locally; then run `python3 plans/Beta-Readiness/sync-beta.py`.

- [x] 1. Gap confirmed (evidence: what's missing or failing)
- [x] 2. Done (code, config, document or decision)
- [ ] 3. Verified on the beta/staging environment (test, drill or check)
- [ ] 4. Docs/plans updated, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Mechanism done and committed as `[BI-016]`; config still holds placeholders (`ACME, Inc.`, `John Doe`, `XX-0000000-X`, `1 Example Street, 00000 Example City, Spain`). **Next (owner):** put the real entity in `frontend/coresync/src/legal/entity.json`, copy it to `backend/src/legal_entity.json` (docs/legal-entity.md), set the same details in the Stripe Dashboard, rebuild web + api/worker/scheduler, check /privacy, /terms, the contact section and a test email on staging. Close when the real values are live.

## Gap

The service provider's identity was nowhere complete: the privacy policy named "CoreSync" as controller with no legal entity or tax id (GDPR Art. 13(1)(a)); the terms didn't say who the contract is with or give the NIF (LSSI art. 10); the contact section showed a hard-coded neighbourhood address; emails had no sender name or postal address (LSSI art. 10, CAN-SPAM). The interim address had been removed from the legal texts, leaving them without one.

## Proposal

Done: one config object, `frontend/coresync/src/legal/entity.json` (name, representative, taxId, address, email) with a twin `backend/src/legal_entity.json` (a test keeps them equal). Legal Markdown uses `{{legal.*}}` placeholders filled and escaped on load (unknown key = error): privacy "Who we are" and the terms' first paragraph in en/es/ru name the entity, address, tax id (and representative in privacy). Contact card, map and map link use the configured address; footer reads `© <year> <entity>`; every email footer (45 templates, HTML and text) adds `<entity> · <address>`. How to populate: `docs/legal-entity.md`. Legal versions not bumped (identity details completed, no change of controller). 0.5 d.

## Decision (only for ⚪ Deferred)

—

## Acceptance criteria

- [x] Privacy policy and terms (en/es/ru) show the entity's name, address, tax id and email from config; no hard-coded identity left
- [x] Every email footer names the entity and its postal address
- [x] Frontend and backend configs can't drift (test)
- [ ] Real values filled in and live on the beta environment; Stripe public business details match
