# B-045 · The app still carries the old plan prices ($0.99 / $2.99), and the landing page has no Pricing section

| Field | Value |
|-------|-------|
| **ID** | B-045 |
| **Type** | Bug |
| **Status** | ✅ Fixed |
| **Severity** | S3 Minor |
| **Area** | Backend · RBAC role seed (`rbac/seed.py`, migration `0058_plan_prices`); Frontend · landing page (`components/Pricing.js`, `routes/Landing.js`, `components/Header.js`, `landing/landing.module.css`, `locales/*/landing.json`, `locales/*/common.json`) |
| **Found in** | Role descriptions (admin roles API), landing page |
| **Related tasks** | I-07.04, I-09.07 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Done.

## Description

The plan prices were set to **Advanced $2.99 / Premium $7.99 a month** (the 2027 deck and `docs/P_and_L_2027_latest.ods`),
but the built-in role descriptions still said "Paid tier ($0.99)" and "Paid tier ($2.99)". They are stored in
`roles` and shown by the admin roles API. `docs/deployment-options.md` §9.1 quoted the same old prices. The prices
appeared nowhere for visitors: the landing page had Home, About and Contact, but no pricing.

## Steps to reproduce

1. `GET /api/v1/admin/roles` as admin, or look at `roles` in MongoDB: Advanced "Paid tier ($0.99)", Premium "Paid tier ($2.99)".
2. Open `/`: no way to see what the plans cost or include.

## Expected

The deck's prices everywhere. A **Pricing** section on the landing page (EN "Pricing", ES "Precios", RU "Тарифы"),
between About and Contact and linked from the header. It shows one card per plan, each with the monthly price and a
plain list of what the plan includes, on a light shadow.

## Fix

- `rbac/seed.py`: descriptions "Paid tier ($2.99 a month)." and "Paid tier ($7.99 a month).". Migration
  `0058_plan_prices` re-runs the seed, so every environment picks them up; roles an admin has edited are left alone.
- `components/Pricing.js`: `PLAN_PRICES` (0 / 2.99 / 7.99 USD) and three cards (Free, Advanced, Premium). Each card
  has a name, a price formatted for the language (`$2.99`, `2,99 US$`, `2,99 $`), "/ month", a one-line summary and
  4–5 features that match the role matrix. A note says prices are in USD and paid plans aren't on sale yet.
- `routes/Landing.js` puts it between About and Contact; the header gets a Pricing link (`nav.pricing`) that
  scrolls there.
- `landing.module.css`: `.pricing` section and `.plan-card` (surface, 12 px radius, `--cs-shadow-md`, equal heights).
  Contact now sits on `--cs-surface`, so the sections still alternate.
- `docs/deployment-options.md` §9.1: the "for scale" note uses $2.99 / $7.99 (≈ $1,100–1,300 a month at 300 payers).

## Tests

- `frontend/coresync/src/__tests__/components/pricing.test.js`: prices, three cards between About and Contact,
  the header link order and its scroll target.
- `backend/test/test_rbac_seed.py::test_plan_prices_migration_updates_seed_owned_descriptions_only`.
- Full suites green: frontend 1302 tests, lint, typecheck, i18n; backend 2293 with the API contract check.
  Checked on the local stack: migration 0058 applied, and screenshots in EN light, RU dark and ES at 390 px.
