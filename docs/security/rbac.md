# Roles and entitlements (RBAC)

Plan: `plans/07` (internal). Code: `backend/src/rbac/`. Features are code (`rbac/features.py`); roles are data.
Code only ever asks "is feature X enabled / what's the limit for this user?", never "is the user premium?".

## Collections (migration 0030)

| Collection | Holds | Notes |
|------------|-------|-------|
| `roles` | `_id` (role id), `name`, `features` (`{"<feature>": {"enabled": bool} \| {"limit": int\|null}}`), `built_in`, `assignable_by_billing`, `version`, `updated_by` | Feature keys contain dots: always write `features` whole |
| `role_assignments` | `user_id`, `role`, `source` (manual/billing/system), `granted_by/at`, `expires_at?`, `revoked_at/by?`, `note`, `active` | `active: true` while live; unique per (user, role) among live rows. Revoke = set `revoked_at` + `$unset active` |
| `rbac_settings` | `{_id: "global", default_role, version}` | Every user implicitly holds `default_role`. Bumping `version` invalidates entitlement caches |
| `usage_counters` | per user/feature/period counts | TTL on `expires_at` |
| `audit_log` | `actor`, `action`, `target_type`, `target_id`, `before`, `after`, `at`, `ip_hash` | Insert-only; kept after account deletion (ids only) |

## Default roles (migration 0031, `rbac/seed.py`)

`free` (default), `premium` (`assignable_by_billing`; `advanced` was retired by migration 0073, I-07.15), `moderator`, `admin`. The matrix is
`ROLE_MATRIX` in `rbac/seed.py` (plans/07 §7.8). Staff roles carry no product features: staff also hold a tier role.

Re-seed after changing the matrix: `cd backend/src && ../.venv/bin/python -m scripts.seed_roles`. It's idempotent.
A role still owned by the seed (`updated_by: "seed"`) follows the matrix; a role an admin edited keeps its values
and only gains features it doesn't define yet.

## Entitlements (`rbac/service.py`)

`entitlements(user_id)` → `Entitlements` (`.enabled(key)`, `.limit(key)`, `.roles`, `.as_dict()`).

- Roles = active assignments (`active: true`, not revoked, not expired) **plus** the default role, which every user
  holds implicitly. Merge: bool = OR, limit = max with `null` (unlimited) winning, undefined → registry default.
  Unknown role ids are ignored.
- Cache: per request (`flask.g`) and per process for 60 s, keyed by `(user_id, rbac_settings.version,
  users.rbac_version)`; an entry also ends when its earliest assignment expires.
- Anything that changes roles must bump a version: `bump_global_version(db)` after a role or settings edit,
  `bump_user_version(db, user_id)` after a grant, revoke or expiry change. The change then applies on the next request.
- Roles are never put in JWTs.

## Granting and revoking roles (`rbac/assignments.py`, CLIs)

`rbac/assignments.py` is the only code that writes `role_assignments` (a test enforces it). `grant` is idempotent
(an existing live grant is kept; a different `expires_at` updates it; an expired row is lapsed and replaced),
`revoke` keeps history (`revoked_at`, `revoked_by`, flag dropped). Both bump `users.rbac_version` and write
`audit_log` (`role.grant`, `role.update`, `role.revoke`, `role.revoke.break_glass`). Billing may only grant roles
with `assignable_by_billing` and never `moderator`/`admin`.

### First admin: manual only

There is **no API, environment variable or sign-up path** that creates an admin. Someone with database access runs,
on a machine with the target environment's config (production: a one-off container with the prod env):

```bash
cd backend/src
../.venv/bin/python -m scripts.grant_role --email founder@example.com --role admin --note "initial admin"
# optional: --expires YYYY-MM-DD (UTC)
../.venv/bin/python -m scripts.revoke_role --email someone@example.com --role admin --note "left the team"
```

With Docker Compose (the image's workdir is `/app/src`):
`docker compose run --rm api python -m scripts.grant_role --email … --role admin --note "…"`.

- The account must exist and have a verified email. `granted_by` is `cli:<os-user>@<host>`.
- `revoke_role` refuses to remove the **last active admin**. `--force-break-glass` overrides it; that is audited as
  `role.revoke.break_glass` and logged as security event `role_revoke_break_glass`.
- `/api/v1/admin/*` is gated by `admin.access` (I-07.09); the interim `ADMIN_EMAILS` list is gone.

### Emergency `mongosh` snippet

Only if the Python CLI can't run. Use the runbook `mongo()` helper (`docs/runbooks/README.md`); replace the email
and note. It does what `grant_role` does: one live assignment, cache invalidation, audit entry.

```javascript
const u = db.users.findOne({email: "founder@example.com", email_verified: true});
if (!u) throw "no verified account with that email";
if (!db.roles.findOne({_id: "admin"})) throw "roles not seeded: run python -m migrations upgrade";
if (!db.role_assignments.findOne({user_id: u._id, role: "admin", active: true})) {
  const now = new Date();
  db.role_assignments.insertOne({user_id: u._id, role: "admin", source: "manual", granted_by: "mongosh:<your name>",
                                 granted_at: now, note: "<why>", active: true});
  db.users.updateOne({_id: u._id}, {$inc: {rbac_version: 1}});
  db.audit_log.insertOne({actor: "mongosh:<your name>", action: "role.grant", target_type: "user", target_id: u._id,
                          before: null, after: {role: "admin", source: "manual", note: "<why>"}, at: now, ip_hash: null});
}
```

To revoke by hand: `updateOne({user_id: u._id, role: "admin", active: true}, {$set: {revoked_at: new Date(),
revoked_by: "mongosh:<your name>"}, $unset: {active: ""}})`, then the same `rbac_version` bump and an audit entry with
`action: "role.revoke.break_glass"`.

## Admin API (`rbac/admin.py`, `rbac/admin_controller.py`)

Every `/api/v1/admin/*` endpoint uses `@admin_required()` (below `@returns_json`, instead of `@token_required`). It
checks, in order: `ADMIN_IP_ALLOWLIST` (optional IPs/CIDRs, 403), a valid token (401), `admin.access` (403, security
event `admin_denied`), **two-step verification** (I-13.05: MFA on the account and a session whose login or last
re-authentication passed the code, token claim `mfa: true`; else 401 `MFA_REQUIRED` with `reason` `enrol` / `login`),
a login within 15 min (401 `REAUTH_REQUIRED`; `POST /auth/reauth`), 60 calls/min per admin
across all admin endpoints (429), then writes an `admin.call` audit entry (`target_id` "GET /api/v1/admin/roles",
query args in `after`) for **every** call, reads included. `admin_required("moderation.access")` for moderator tools.

| Endpoint | |
|----------|-|
| `GET /api/v1/admin/features` | Registry |
| `GET …/roles` · `GET …/roles/<id>` | Roles (+ `active_assignments`, `default_role`) |
| `POST …/roles` | `{_id, name, description?, features?, assignable_by_billing?}` → 201; 409 `ROLE_EXISTS` |
| `PUT …/roles/<id>` | Replace the editable fields (`built_in` kept; `_id` immutable) |
| `PATCH …/roles/<id>/features` | `{"<key>": {...} \| null}`; null removes the key (registry default applies) |
| `DELETE …/roles/<id>` | 204; 409 `ROLE_BUILT_IN` / `ROLE_IS_DEFAULT` / `ROLE_IN_USE` (active assignments) |
| `GET …/errors`, `GET …/csp-reports` | Error groups (I-12.12) and CSP reports (I-13.16), same gate |
| `GET …/users/<id>/roles` | `{active, history, default_role}` assignments (I-07.10) |
| `GET …/users/<id>/entitlements` | Fresh (uncached) merge: features, roles, assigned, plan, `valid_until` |
| `POST …/users/<id>/roles` | `{role, note, expires_at?}` (note required; source is always `manual`) → 201 created / 200 unchanged or updated; staff roles need a verified email (409 `EMAIL_NOT_VERIFIED`); security event `staff_role_granted` |
| `DELETE …/users/<id>/roles/<role>?note=` | 204; 409 `OWN_ADMIN_ROLE` (your own admin), 409 `LAST_ADMIN`; 404 if not held |
| `GET …/audit?actor=&target=&target_type=&action=&from=&to=&before=&limit=` | Newest first, ≤ 200 a page; `next_before` pages back |
| `GET/PUT …/settings` | `{default_role}`: must exist and carry no staff access (409); bumps the global version; audited `settings.update` |

Features are validated against the registry (400 `VALIDATION_ERROR`); staff roles can't be `assignable_by_billing`.
Each change bumps the role's `version` and the global version (applies on the next request in every process),
sets `updated_by: "user:<id>"` (so the seed no longer overwrites it) and writes `role.create` / `role.update` /
`role.delete` with before/after.

## Enforcing in controllers (`rbac/decorators.py`, `rbac/usage.py`)

```python
@bp.route("/social/invites", methods=["POST"])
@returns_json
@token_required
@requires_feature("social.enabled")              # 403 FEATURE_NOT_AVAILABLE {feature}
def send_invite():
    check_limit("social.invites_per_week",       # 403 LIMIT_REACHED {feature, limit, resets_at}
                usage=lambda uid: count_invites_since(uid, week_start()))
    ...

@uses_quota("suggestions.requests_per_day")      # counter-based (no natural record to count)
```

- RBAC checks go below `@token_required`. `check_limit` raises `Denied`; the app's error handler returns the 403.
- Prefer `usage=` (count the source data). Counters (`usage_counters`) are only for things without a record:
  `consume()` is an atomic conditional upsert, periods are UTC calendar day / week (Monday) / month, documents
  expire 7 days after the period. A counted call stays counted even if the handler fails afterwards.
- Frontend messages: `errors.FEATURE_NOT_AVAILABLE` / `errors.LIMIT_REACHED` (upgrade prompts come with I-07.13).

`integrations.webhooks` (Premium, I-15.13) gates creating, re-enabling, testing and redelivering webhooks, and is
checked again when an event is emitted (a downgraded account stops sending).

**Not wired yet (no feature to gate):** `social.*` (plan 6) and `suggestions.ai` (plan 16): their tasks must add
the checks listed in plans/07 §7.8 when the endpoints land. `suggestions.values` stays ungated: the values catalogue is
public (no account) and on for every tier. `goals.max_per_value` (default unlimited) isn't enforced yet.

Tests that exercise a paid feature for its own sake use `default_role(db, "premium")` from `conftest.py`.

## Frontend mirror (`GET /me/entitlements`, `useEntitlement`)

`GET /me/entitlements` (also `/api/v1/…`, `Cache-Control: no-store`) →
`{features: {"<key>": bool | int | null}, roles: [...], plan: "premium", plan_name: "Premium"}`. The plan is the most
recently granted `assignable_by_billing` role, else the default role; staff roles are never the plan.

`AuthContext` loads it after login and after every token refresh, clears it on logout, and reloads it whenever any
authenticated API call returns 403 `FEATURE_NOT_AVAILABLE` / `LIMIT_REACHED` (`setEntitlementDeniedHandler` in
`util/api/client.js`). `refreshEntitlements()` reloads on demand. In components:

```js
import { useEntitlement, usePlan } from '../context/useEntitlement';
const compare = useEntitlement('reports.compare');   // true | false | undefined (unknown)
const maxValues = useEntitlement('values.max');               // number | null (unlimited) | undefined
if (compare === false) { /* hide or explain */ }             // never hide on undefined
```

The hook reads `useAuth()`, so tests that mock `useAuth` can pass `entitlements: {features: {...}}`.

`GET /me/entitlements` also carries `staff_mfa_required` (staff without MFA); the SPA shows `StaffMfaBanner`
linking to `/settings/security`.

### Upgrade prompts (I-07.13)

Roles carry `rank` (tier order; free 0, premium 2; migration 0033). `rbac/upgrades.py` picks the
lowest-ranked `assignable_by_billing` role that would enable a feature or allow more; it goes into every 403
(`upgrade`) and into `GET /me/entitlements` as `upgrades: {key: {plan, plan_name, limit?}}`. In the SPA:

- every API error with these codes gets a localized message (`errors:plan.*`: feature names, limit, reset time,
  next plan), so no plan 403 shows as a generic error;
- `<UpgradePrompt feature="reports.compare" />` (or `limit={n}`, or `error={apiError.body}`) shows the hint with a
  link to the help page `plans`, instead of a dead button. Used for report compare and the value limit.

## What is gated today

| Feature | Where | Behaviour |
|---------|-------|-----------|
| `values.max` | `POST /users/<id>/values`, `POST …/values/<id>/restore` (I-07.07) | Counts **active** (not archived) values; 403 `LIMIT_REACHED` with `resets_at: null`. Existing values stay editable and archivable even when a downgrade leaves the user over the limit |
| `reports.history.max_snapshots` / `max_age_days` | `report/retention.py` (I-02.20) | Snapshots beyond either limit get `hidden_at` (out of every report endpoint) and are deleted after 30 days; a later upgrade un-hides them. Applied after each new snapshot and daily |
| `reports.enabled` | `GET /users/<id>/report`, `POST …/reports` (I-07.14) | 403 `FEATURE_NOT_AVAILABLE` (on for every tier; an off switch) |
| `reports.compare` | `GET …/reports/compare`, and `GET …/reports/why?a=&b=` (an arbitrary pair) (I-07.14) | 403; plain `/reports/why` (latest two) stays free. The report page hides "Compare reports" |
| `reports.simulator` | `POST …/report/simulate` (RP-04) | 403 `FEATURE_NOT_AVAILABLE`; the card shows `UpgradePrompt`. On for every plan (RI-002: free and paid, switched by the `report_simulator` rollout flag) |
| `reports.auto_weekly` | `report/weekly.create_weekly` (I-07.14) | Free users' weekly job returns `not_in_plan`; schedules stay, so an upgrade just works |
| `suggestions.goals` · `suggestions.goals_shown` | `GET …/suggestions/goals` (I-07.14) | 403 when off; at most `goals_shown` ideas per request (free 5, paid unlimited; migration 0032 adds the key) |
| `suggestions.actions` | `GET …/suggestions/actions` (I-07.14) | 403 for free; `useActionSuggestions` makes no request when it's `false` |
| `ai.requests_per_day` | every AI draft endpoint via `ai.access.run` (I-16.04) | Free 3, Premium 30 a day; 403 `LIMIT_REACHED` with `resets_at`; cache hits, safety answers and failed calls are refunded; the weekly recap job doesn't count (`quota=False`). Also needs AI opt-in (403 `AI_OPT_IN_REQUIRED`) and the kill switch off (503 `AI_DISABLED`); [docs/ai/README.md](../ai/README.md) |
| `social.enabled` | invites, Discover, contacts (`@requires_feature`, I-06) | 403 `FEATURE_NOT_AVAILABLE`; on for every tier, the `social` rollout flag decides visibility |
| `social.match_pages_per_day` | `GET …/social/matches` (Discover, `@uses_quota`, I-06.09) | Free 3, Premium 10 pages a day |
| `social.invites_per_week` · `social.max_contacts` | sending / accepting invites (I-06) | Free 1 / 3, Premium 30 / unlimited; 403 `LIMIT_REACHED` |
| `social.chat` | sending chat messages (I-06.15) | Paid tiers; free users can still read and mark read |
| `integrations.webhooks` | creating, re-enabling, testing and redelivering webhooks (I-15.13) | Premium only; a downgraded account stops sending (its endpoints stay and resume after an upgrade) |
| `admin.access` · `moderation.access` | staff APIs (`@admin_required`) | Staff roles only; with MFA and a recent login |
| `suggestions.values` · `suggestions.ai` · `goals.max_per_value` | — | In the registry and the role matrix, not enforced by any endpoint yet (`suggestions.ai`: Premium flag kept for a hosted AI model; AI drafts use `ai.requests_per_day`) |
| `suggestions.requests_per_day` | both suggestion endpoints, `@uses_quota` (I-07.14) | 403 `LIMIT_REACHED` with `resets_at` (UTC midnight); events (`POST …/suggestions/events`) don't count; a refused feature doesn't use quota |
