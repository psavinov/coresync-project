# SF-041 · Stripe billing shipped after the review: not in the privacy policy, inventories or threat model; the Stripe customer outlives account erasure

| Field | Value |
|-------|-------|
| **ID** | SF-041 |
| **Type** | Privacy finding |
| **Status** | ✅ Fixed |
| **Severity** | Medium |
| **Fix now** | Yes: code and documents are in the repo; the policy wording gets the same lawyer review as SF-039. Must close before `BILLING_ENABLED` is switched on |
| **Area** | Privacy · billing / Backend · billing |
| **Found in** | Follow-up review (manual code and config review of `main` at 2a9ca34) |
| **Reference** | GDPR Art. 5(1)(e), 13(1)(e)-(f), 17, 28, 30, 44-46; ASVS V14.2 |
| **Related tasks** | SR-13, SR-21, SR-22, SF-035, SF-039, E-10, E-10.16, E-13.05 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Fixed · ⚪ Accepted (risk accepted / false positive, with rationale below). Tick each step when it's finished and merged locally; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Confirmed (PoC / failing test / config evidence)
- [x] 2. Fix (or decision recorded for ⚪)
- [x] 3. Regression test
- [x] 4. Retested, docs/plans updated (ASVS sheet, RoPA, threat model as relevant), finding closed

### Resume notes

- found; nothing changed. Billing is off in the beta (`BILLING_ENABLED` default false), so no customer data flows to Stripe yet.
- Fixed in `be557f7`. Privacy policy (en/es/ru) names Stripe (entity, data, purpose, legal bases, US transfer under DPF/SCCs, retention); cookie notice has a "Payment pages" section; `privacy` version bumped in `auth/consents.py` and `legal/pages.js` (everyone re-accepts once, test). Erasure: `billing.service.forget_customer` deletes the Stripe customer when no invoice was finalised, else clears email, name, phone, address, shipping, locales and `metadata.user_id` (tests for both cases and for the retention path; both calls also run against the Stripe sandbox on a throwaway customer, since deleted). `retention.md` has billing, webhook log and Stripe-side rows; threat model §3 rewritten for the built code (B9–B11); data map and third-party list updated; SR-13 re-walked (section "Re-walk against the built code"). **Policy wording still needs the lawyer/gestor review** (invoice retention period, Stripe's controller role).

## Description

SR-13 closed as "N/A: billing not built". Stripe billing was merged (`fec46f2` and later: `backend/src/billing/`, pricing and subscription UI) and has had no security or privacy review. The code review of this pass found the integration itself sound (see Analysis), but the accountability side was never updated:

1. `frontend/coresync/src/legal/content/{en,es,ru}/privacy.md` don't name Stripe (or any payment processor) as a recipient, the data sent, or the transfer to the US; `cookies.md` doesn't mention the Stripe-hosted pages.
2. `inventory/third-parties.md` ("Stripe: not built"), `inventory/data-map.md` ("Stripe: none"), `docs/security/threat-model.md` §3 ("designed, not built"; assumption 7 "no Stripe integration is enabled; needs this model updated first") and `docs/privacy/retention.md` (no row for `billing_customers`, `subscriptions`, `billing_events`, Stripe-side records) are stale.
3. Erasure: `util/account_deletion` cancels subscriptions and deletes our `billing_customers` / `subscriptions` rows, but the **Stripe Customer** (email, name, billing address, `metadata.user_id` = our internal id) is never deleted or anonymised. A customer is created at the first click on Checkout (`service.ensure_customer`), so people who never paid (no invoice, no tax record to keep) also stay in Stripe indefinitely.

## Impact

Once billing is enabled: personal data goes to a processor the policy doesn't disclose (Art. 13), with no retention period and no erasure for the Stripe-side copy (Art. 17, 5(1)(e)); the RoPA/DPIA work (SF-035) would be written from inventories that say the flow doesn't exist. No special-category data is sent (name, email, address, plan). Likelihood certain at launch of paid plans × moderate impact (regulatory, not a breach): Medium.

## Steps to reproduce / evidence

1. `grep -ci "stripe\|payment" frontend/coresync/src/legal/content/en/privacy.md` → 0.
2. `docs/security/threat-model.md:14,134,234`; `inventory/data-map.md:83`; `inventory/third-parties.md:20`.
3. `backend/src/billing/service.py:118-141` (`ensure_customer` sends email, name, locale, `metadata.user_id`); `util/account_deletion.py:22-24,43-50` (no call that deletes the customer); `billing/service.py:500-520` (`cancel_for_deletion` only cancels subscriptions).

## Expected

The policy, inventories, threat model and retention schedule describe the Stripe flow before it is switched on; on erasure the Stripe customer is deleted when it has no invoices, and otherwise reduced to what tax law requires (invoices kept by Stripe, `metadata.user_id` removed), with the period stated.

## Analysis

Checked in this pass and found sound: webhook signature with timestamp tolerance and event-id dedupe (`stripe_api.verify_signature`, `service.record_event`); state always re-read from Stripe, never from the redirect or the event body; plan and price chosen server-side; billing can't grant staff roles; config refuses a live key in dev mode and a key without `whsec_` outside it; `/users/<id>/subscription` is owner-only; card data never reaches us (hosted Checkout/Portal, SAQ A). Abuse cases are in SF-042.

Fix idea: (a) policy + cookie notice text in three languages, version bump so re-consent shows it; (b) update the four documents above and re-run SR-13's checklist against the built code; (c) in `erase_user_data`, after cancelling: `DELETE /v1/customers/<id>` when the customer has no finalized invoice, else update the customer to drop `metadata.user_id` and record the retention basis; (d) add the rows to `retention.md` and the export README (the export already includes `subscriptions` and `billing_customers`).

## Acceptance criteria

- [x] Privacy policy (en/es/ru) names Stripe, the data, the purpose, the legal basis and the transfer safeguard; consent/document version bumped
- [x] `third-parties.md`, `data-map.md`, threat model §3 and `retention.md` describe billing as built
- [x] Erasure deletes or minimises the Stripe customer; test with a fake Stripe client for both cases (no invoices / with invoices)
- [x] SR-13 checklist re-walked against the built code and its result recorded
