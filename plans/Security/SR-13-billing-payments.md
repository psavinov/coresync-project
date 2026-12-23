# SR-13 · Billing and payments

| Field | Value |
|-------|-------|
| **ID** | SR-13 |
| **Type** | Review |
| **Status** | ✅ Done |
| **Phase** | P3 · Feature deep dives |
| **Estimate** | 0.5 d |
| **Depends on** | SR-08 |
| **Standards** | PCI DSS SAQ A scope, ASVS V2.3 |
| **Related tasks** | plan 10 |
| **Owner** | Claude (review pass) |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Scope confirmed: code paths, routes and data listed
- [x] 2. Review checklist walked (every item ticked or marked N/A with a reason)
- [x] 3. Suspected issues verified (PoC, test or config evidence)
- [x] 4. Findings filed as `Findings/SF-NNN-*.md` and listed below
- [x] 5. Summary written, outputs saved, review marked ✅

### Resume notes

- Done as a pre-build review. Billing (plan 10) isn't built; no findings. Repeat this checklist when Stripe lands (gate listed in Summary).

## Objective

Nobody gets paid features without paying, and card data never touches our systems.

## Scope

**In:**

- Checkout, customer portal, Stripe webhooks, entitlement storage, invoices, refunds, plan changes

**Out:** see README rules of engagement.

## Review checklist

- [x] Card data only in Stripe-hosted elements → N/A: no Stripe code, SDK, keys or CSP entries (`grep -ri stripe` hits only a comment in `frontend/coresync/src/security/headers.js`: "Stripe (plan 10) … not used yet"); no card fields anywhere. SAQ A holds trivially
- [x] Entitlements from verified webhooks only → N/A today; paid roles are granted only by staff (`POST /api/v1/admin/users/<id>/roles`, always `source: manual`, `test_rbac_admin_users.py:135`). Guardrails already in place for the future webhook: `Assignment(source="billing")` can't hold staff roles (model validator, `rbac/models.py:112`), `assignments.grant` refuses roles without `assignable_by_billing` (`rbac/assignments.py:68`), roles can't be both staff and billing-assignable (`rbac/models.py:81`); nothing calls `source="billing"` yet
- [x] Price/plan ids server-side → N/A (no checkout). `upgrade hints` (`rbac/upgrades.py`) only name billing-assignable roles; no endpoint lets a user pick or change a role (`/me/entitlements` is read-only)
- [x] Webhook replay/out-of-order, idempotency → N/A (no webhook). Note for plan 10: verify `Stripe-Signature` with tolerance, store processed event ids (unique index), derive state from the object fetched from Stripe, not the event order
- [x] Customer id bound to user, portal/invoices → N/A (no customer objects)
- [x] Downgrade/cancel/refund, deletion → N/A; role expiry exists (`role_assignments.expires_at`) and erasure deletes `role_assignments`. Plan 10 must add Stripe customer deletion/retention to `util/account_deletion` and the RoPA
- [x] Tax/invoice data → N/A: no address or VAT id fields in any model (`db/model/*`)

## Method & tools

Stripe CLI test mode, webhook replay

## Outputs

- Findings filed: none (feature not built); SF-041, SF-042 on the re-walk (below)

## Findings

| ID | Finding | Severity | Status |
|----|---------|----------|--------|
| — | No findings (billing not built) | — | — |
| [SF-041](Findings/SF-041-stripe-billing-not-in-privacy-docs-customer-kept-after-erasure.md) | Stripe not in the privacy policy, inventories, threat model; Stripe customer kept after erasure | Medium | ✅ Fixed |
| [SF-042](Findings/SF-042-billing-trial-reset-and-disputes-keep-entitlement.md) | Trial reset by re-registering; refunds and chargebacks keep the paid role | Low | ✅ Fixed |

## Summary

**Covered:** confirmed billing is absent end to end (backend, SPA, CSP, compose, models) and reviewed the RBAC hooks a
billing integration will use.

**Solid:** billing can't grant staff roles by construction (model + service checks, tests); paid features are gated
server-side by `requires_feature` / limits (SR-06 matrix), so a future checkout only has to create a role assignment.

**Gate for plan 10 (repeat SR-13 before enabling payments):** Stripe Checkout/Elements only (SAQ A), CSP additions
limited to `js.stripe.com`/`api.stripe.com`, signed webhooks with event-id dedupe, server-chosen price ids,
customer ↔ user binding checked on portal/invoice endpoints, erasure + retention (invoice retention period per Spanish tax/commercial law, confirm with
legal) in RoPA, Stripe added to the data map and SR-22 processor list.

## Re-walk against the built code (SF-041)

Billing was merged (`backend/src/billing/`, off in the beta). The checklist again, against the code:

- [x] Card data only in Stripe-hosted pages: Checkout and Portal by redirect (`service.create_checkout` / `create_portal`); no Stripe script, element or CSP origin in the SPA (`security/headers.js`). SAQ A
- [x] Entitlements from verified webhooks only: `stripe_api.verify_signature` (HMAC + 300 s tolerance), event id stored first with a unique `_id` (`record_event`), worker re-reads the subscription from Stripe (`_handle`); the success redirect grants nothing; `source="billing"` can't hold staff roles (`test_billing_never_grants_staff_roles`)
- [x] Price/plan ids server-side: the client sends a plan key and interval; `_price` maps them to the synced price id
- [x] Webhook replay/out-of-order: duplicates answered `duplicate: true` and skipped; state taken from Stripe's current object, not the event order; sweep retries unfinished events
- [x] Customer id bound to user: checkout and portal take the customer from `billing_customers` by the signed-in user's id (`g.current_user`), never from the request; `/users/<id>/subscription` is owner-only (403 test)
- [x] Downgrade/cancel/refund, deletion: deletion cancels subscriptions first and stops on a Stripe outage (E-10.16); full refunds and lost disputes now end the plan (SF-042); erasure now deletes or minimises the Stripe customer (SF-041)
- [x] Tax/invoice data: billing address and tax ids collected by Stripe Checkout only; we store none. Invoice retention stated in `docs/privacy/retention.md` (up to 6 years, gestor to confirm, E-10.20)
- [x] Disclosure: privacy policy (en/es/ru) names Stripe, the data, purpose, legal basis and the US transfer safeguard; cookie notice covers the Stripe pages; data map, third-party list and threat model §3 updated
- [x] Config: live key refused in dev mode, `whsec_` secret required outside it (`config.py`)

## Acceptance criteria

- [x] Every checklist item is ticked or N/A with a reason
- [x] Every confirmed issue has an SF file; no finding lives only in notes
- [x] Outputs saved and linked above
