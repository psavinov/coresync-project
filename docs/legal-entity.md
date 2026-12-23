# Legal entity config

Who runs CoreSync is data, kept in one config object, not typed into pages and emails. The defaults are
placeholders (`ACME, Inc.`, `John Doe`, a dummy tax id and address): **replace them before going live.**

## Where it lives

| File | Read by |
|------|---------|
| `frontend/coresync/src/legal/entity.json` | the web app (`src/legal/entity.js` exports `LEGAL_ENTITY`) |
| `backend/src/legal_entity.json` | the backend (`email_delivery/templates.py`) |

The two files must be identical: the web app and the API are built from separate Docker contexts, so each has its
own copy. `src/__tests__/legal/legal.test.js` fails when they differ.

```json
{
  "name": "ACME, Inc.",
  "representative": "John Doe",
  "taxId": "XX-0000000-X",
  "address": {
    "street": "1 Example Street",
    "postalCode": "00000",
    "city": "Example City",
    "country": "Spain"
  },
  "email": "info@coresync.me"
}
```

| Key | What to put there |
|-----|-------------------|
| `name` | The registered name of the legal entity, exactly as registered, with its legal form (`CoreSync Labs, S.L.`). For a sole trader (autónomo), their full name. |
| `representative` | The person who represents the entity: its director or administrator, or, if the entity is established outside the EU, its EU representative under GDPR Art. 27. |
| `taxId` | The tax identification number: NIF/CIF in Spain (`B12345678`); for an EU VAT-registered entity, the VAT number (`ESB12345678`) works too. |
| `address` | The registered office (domicilio social), not a mailbox: `street` with number, floor and door; `postalCode`; `city`; `country` in English (it is shown as written in every language). |
| `email` | The contact address for legal and privacy questions. |

Every key must be filled in: an empty value makes the legal pages throw and the tests fail.

## Where it is shown, and why

| Place | Shows | Required by |
|-------|-------|-------------|
| Privacy policy, "Who we are" (`/privacy`) | name, address, tax id, representative, email | GDPR Art. 13(1)(a): identity and contact details of the controller and its representative |
| Terms of service, first paragraph (`/terms`) | name, tax id, address, email | LSSI art. 10: the provider's name, address, email and NIF, permanently and directly reachable; consumer law: who the contract is with |
| Cookie notice, last paragraph (`/cookies`) | email | contact point for the notice |
| Landing page, Contact section | name, address (card), map and "Open in Google Maps" for the address | LSSI art. 10 (address reachable from the site) |
| Site footer | `© <year> <name>` | copyright holder |
| Every email's footer (HTML and plain text) | `<name> · <address>` | LSSI art. 10 and CAN-SPAM (sender's postal address in commercial email) |

In the legal Markdown (`frontend/coresync/src/legal/content/<lang>/*.md`) the values are placeholders:
`{{legal.name}}`, `{{legal.representative}}`, `{{legal.taxId}}`, `{{legal.address}}` (formatted
`street, postalCode city, country`) and `{{legal.email}}`. They are filled in, HTML-escaped, when the page loads
(`fillLegalPlaceholders` in `src/legal/entity.js`); an unknown key is an error. Don't put a placeholder inside a link
target (`(mailto:{{legal.email}})`): the Markdown build only accepts literal link targets.

Not covered here: **invoices and receipts** are issued by Stripe. Set the same legal name, address and tax id in the
Stripe Dashboard (Settings › Business › Public details, and Settings › Tax for the tax registration) so they appear
on invoices (see `docs/billing.md`).

## How to change it

1. Edit `frontend/coresync/src/legal/entity.json`, then copy it over the backend's:
   ```bash
   cp frontend/coresync/src/legal/entity.json backend/src/legal_entity.json
   ```
2. Run the checks:
   ```bash
   cd frontend/coresync && npx vitest run src/__tests__/legal
   cd backend && .venv/bin/python -m pytest -q test/test_email_templates.py
   ```
   Email snapshots don't contain the entity, so they don't need updating. No email template rebuild is needed
   either: the footer value is filled in when an email is sent.
3. Rebuild and deploy the web image and the backend images (both read the file at build or start time).
4. Legal versions: correcting or completing the entity's details does not need new consent, so leave
   `LEGAL_VERSIONS` (`src/legal/pages.js`) and `CONSENT_VERSIONS` (backend `auth/consents.py`) alone. If the
   **entity itself** changes (a different company takes over the service), that is a change of controller and of
   contracting party: bump the `privacy` and `terms` versions in both places so every user is asked to accept again.
