# 7. RBAC plan: roles, configurable feature entitlements, admin-only API

**Status:** implemented · [tracker](Decomposition-internal/PROGRESS.md)

The text below is the original plan. "Today" and "current" describe the app before it was implemented.

## 7.1 Current state
- **No roles.** Every authenticated user can do everything; access control is only "you may touch your own `user_id`".
- No admin, no moderation, no limits per plan. Rate limits are per-IP and technical only.
- The business model (one-pager) needs tiers: **basic (free), advanced ($0.99), premium ($2.99)**. Plans 2, 3 and 6 add features that should differ per tier: report history depth, social access, suggestions.

## 7.2 Concepts

| Concept | Meaning |
|---------|---------|
| **Feature** | A named capability defined **in code** (registry): a boolean switch and/or a numeric limit, e.g. `social.enabled`, `reports.history.max_snapshots` |
| **Role** | A **DB document** mapping features to values (enabled / limit / period). Configurable at runtime through the admin API |
| **Role assignment** | User ↔ role, with source (`manual`, `billing`, `system`), optional expiry, and audit fields |
| **Entitlements** | The effective, merged feature values for a user (the union of their active roles) |

Roles are data; features are code. Code only ever asks *"is feature X enabled / what's the limit for this user?"* and never *"is the user premium?"*. Pricing changes then need no deploy.

## 7.3 Feature registry (code)

```python
# rbac/features.py
FEATURES = {
  # reports (plan 2)
  "reports.enabled":                {"type": "bool",  "default": True},
  "reports.history.max_snapshots":  {"type": "limit", "default": 4},        # None = unlimited
  "reports.history.max_age_days":   {"type": "limit", "default": 30},
  "reports.auto_weekly":            {"type": "bool",  "default": False},
  "reports.compare":                {"type": "bool",  "default": False},
  # suggestions (plan 3)
  "suggestions.values":             {"type": "bool",  "default": True},
  "suggestions.goals":              {"type": "bool",  "default": True},
  "suggestions.actions":            {"type": "bool",  "default": False},
  "suggestions.requests_per_day":   {"type": "limit", "default": 50, "period": "day"},
  "suggestions.ai":                 {"type": "bool",  "default": False},
  # social (plan 6)
  "social.enabled":                 {"type": "bool",  "default": False},
  "social.invites_per_week":        {"type": "limit", "default": 3, "period": "week"},
  "social.chat":                    {"type": "bool",  "default": False},
  "social.max_contacts":            {"type": "limit", "default": 10},
  # planning
  "values.max":                     {"type": "limit", "default": 10},
  "goals.max_per_value":            {"type": "limit", "default": None},
  "actions.google_calendar":        {"type": "bool",  "default": True},
  # staff
  "admin.access":                   {"type": "bool",  "default": False},
  "moderation.access":              {"type": "bool",  "default": False},
}
```
- The admin API **rejects unknown feature keys or wrong types**, so typos can't silently grant nothing.
- Defaults apply when no role defines a feature (safe, least privilege).

## 7.4 Data model (DB)

```text
roles {
  _id: "free" | "advanced" | "premium" | "moderator" | "admin" | <custom>,
  name, description,
  features: { "social.enabled": {"enabled": true}, "social.invites_per_week": {"limit": 20}, … },
  built_in: true,               # built-in roles can be edited but not deleted
  assignable_by_billing: true,  # only these can be granted by the billing webhook
  version: 7, updated_at, updated_by
}

role_assignments {
  _id, user_id, role, source: "manual" | "billing" | "system",
  granted_by, granted_at, expires_at?, revoked_at?, revoked_by?, note
}  idx (user_id, revoked_at), unique active (user_id, role)

rbac_settings { _id: "global", default_role: "free", version }        # bumping version invalidates caches

usage_counters { _id: "<user>:<feature>:<period_start>", user_id, feature, period_start, count }  TTL after period

audit_log { _id, actor, action, target_type, target_id, before, after, at, ip_hash }   # insert-only
```

- Every user implicitly has `rbac_settings.default_role` (no assignment row needed), so existing users become "free" with no migration.
- Billing later (Stripe): a webhook creates or extends a `billing` assignment with `expires_at = current_period_end + grace`. Cancellation lets it expire.

## 7.5 Effective entitlements & enforcement

```python
# rbac/service.py
def entitlements(user_id) -> dict:
    roles = active_roles(user_id) or [default_role]     # assignments not revoked, not expired
    # Merge: bool = OR; limit = max (None = unlimited wins); unknown → registry default
    ...
# cached per request (flask.g) and in-process for 60 s, keyed by (user_id, rbac version, assignments version)
```

Decorators and helpers used by controllers:

```python
@bp.route("/social/invites", methods=["POST"])
@returns_json
@token_required
@requires_feature("social.enabled")                     # 403 {code: FEATURE_NOT_AVAILABLE, feature}
def send_invite(): 
    check_limit("social.invites_per_week",              # 403 {code: LIMIT_REACHED, feature, limit, resets_at}
                usage=lambda u: count_invites_since(u, week_start()))
    ...
```
- **Counting**: prefer counting the source data (invites this week, snapshots stored). Use `usage_counters` with atomic `$inc` only for things without a natural record (suggestion requests).
- **Data limits on downgrade**: never delete user content immediately. For report history, the retention job hides snapshots beyond the limit (keeping them 30 days in case of re-upgrade, then deletes them). For `values.max`, creating more is blocked but existing ones stay editable.
- **Where enforced**: always in the backend. The FE only mirrors it.
- **JWT**: roles are **not** embedded in tokens (changes must apply immediately). Look them up per request through the cache; role changes bump a per-user assignments version to invalidate.

### Frontend
- `GET /me/entitlements` → `{features: {...}, roles: ["premium"], plan_name}`, loaded after login and on refresh.
- `useEntitlement("social.enabled")` hook: hide or disable features, and show **upgrade prompts** ("Available on Advanced") instead of dead buttons.
- Handle 403 `FEATURE_NOT_AVAILABLE` / `LIMIT_REACHED` gracefully with localized messages (plan 1 error codes).

## 7.6 Admin-only API (no UI)

All under `/admin/*`, protected by `@requires_feature("admin.access")` **plus**:
- **recent authentication**: the access token must come from a login within the last 15 min (`auth_time` claim, plan 03), otherwise 401 `REAUTH_REQUIRED`;
- a stricter rate limit, and audit logging of every call (including reads of user data);
- optional IP allow-list (`ADMIN_IP_ALLOWLIST`), and MFA (TOTP) later.

| Endpoint | Purpose |
|----------|---------|
| `GET /admin/features` | Registry (keys, types, defaults) |
| `GET /admin/roles` · `GET /admin/roles/{id}` | List / read |
| `POST /admin/roles` · `PUT /admin/roles/{id}` · `PATCH /admin/roles/{id}/features` | Create / replace / partially update (validated against the registry; bumps version; audited) |
| `DELETE /admin/roles/{id}` | Only non-built-in roles with no active assignments |
| `GET /admin/users/{id}/roles` · `GET /admin/users/{id}/entitlements` | Inspect |
| `POST /admin/users/{id}/roles {role, expires_at?, note}` · `DELETE /admin/users/{id}/roles/{role}` | Grant / revoke (audited) |
| `GET /admin/audit?actor=&target=&from=` | Audit log |
| `PUT /admin/settings {default_role}` | Global settings |
| Moderation endpoints (plan 6) | Under `moderation.access` |

Safety rules:
- Nobody can grant `admin` through the API unless they already have `admin.access`, and **you can't revoke the last active admin** (409).
- An admin can't remove their own admin role (prevents lock-out by accident).
- Billing webhooks may only grant roles with `assignable_by_billing = true` (never admin or moderator).

## 7.7 First admin: manual only

There is **no API, environment variable or sign-up path** that creates the first admin. It's granted by someone with direct server and database access:

```bash
# on a machine with DB access (production: a one-off container/job with the prod env)
cd backend/src
../.venv/bin/python -m scripts.grant_role --email founder@coresync.me --role admin --note "initial admin"
```
- The script looks up the user by normalised email (they must already have signed up and verified their email), inserts a `role_assignments` row (`source: "manual"`, `granted_by: "cli:<os-user>@<host>"`), writes an `audit_log` entry, and prints a confirmation.
- It refuses if the role doesn't exist, and it's idempotent.
- An equivalent documented `mongosh` snippet exists for emergencies.
- `scripts/revoke_role` mirrors it (respecting the last-admin rule unless `--force-break-glass` is given, which is audited loudly).

## 7.8 Default role matrix (seeded, editable later)

| Feature | free | advanced ($0.99) | premium ($2.99) | moderator | admin |
|---------|------|------------------|-----------------|-----------|-------|
| `values.max` | 10 | 25 | unlimited | – | – |
| `reports.history.max_snapshots` / `max_age_days` | 4 / 30 | 52 / 365 | unlimited | – | – |
| `reports.auto_weekly` · `reports.compare` | ✗ · ✗ | ✔ · ✔ | ✔ · ✔ | – | – |
| `suggestions.values` · `.goals` · `.actions` | ✔ · ✔ (5 shown) · ✗ | ✔ · ✔ · ✔ | ✔ · ✔ · ✔ | – | – |
| `suggestions.requests_per_day` | 50 | 200 | 1000 | – | – |
| `suggestions.ai` | ✗ | ✗ | ✔ | – | – |
| `social.enabled` · `social.chat` | ✔ (discover + receive invites) · ✗ | ✔ · ✔ | ✔ · ✔ | – | – |
| `social.invites_per_week` · `social.max_contacts` | 1 · 3 | 10 · 50 | 30 · unlimited | – | – |
| `actions.google_calendar` | ✔ | ✔ | ✔ | – | – |
| `moderation.access` | ✗ | ✗ | ✗ | ✔ | ✔ |
| `admin.access` | ✗ | ✗ | ✗ | ✗ | ✔ |

Staff roles carry no product features themselves; staff also hold a normal tier role, and the union applies. Seeding is an idempotent migration (`scripts/seed_roles.py`) that creates missing roles and features but **never overwrites** values an admin already changed (it compares against `updated_by`).

## 7.9 Implementation structure

```
backend/src/rbac/
  features.py      registry
  models.py        Pydantic: Role, FeatureGrant, Assignment (validation against registry)
  service.py       entitlements(), active_roles(), caching, merge rules
  decorators.py    requires_feature, check_limit, requires_recent_auth
  admin_controller.py
  usage.py         counters
scripts/grant_role.py, scripts/revoke_role.py, scripts/seed_roles.py
```

## 7.10 Testing
- Merge semantics (bool OR, limit max, None = unlimited, expired or revoked roles ignored, default role fallback).
- Decorators: 403 codes, limit reset by period, counters atomic under concurrency.
- Admin API authorisation matrix (anonymous / user / moderator / admin), recent-auth requirement, audit entries written, validation of unknown features.
- Last-admin and self-revoke protection, CLI script idempotency, billing-only roles.
- Cache invalidation: a role change takes effect on the next request (within the 60 s TTL, or immediately via version bump).
- FE: entitlement hook, upgrade prompts, graceful 403 handling.

## 7.11 Phases & estimates

| Phase | Scope | Est. |
|-------|-------|------|
| 1 | Registry, models, roles/assignments/settings collections, seed script, entitlement service + cache | 3 d |
| 2 | Decorators + usage counters; apply to existing features (values.max, Google Calendar) | 2 d |
| 3 | Admin API + audit log + recent-auth + CLI grant/revoke | 3 d |
| 4 | FE entitlements hook, upgrade prompts, error handling | 2 d |
| 5 | Wire the plan 2, 3 and 6 features as they land | +0.5 d each |
| 6 | (Later) Stripe billing → role assignments via webhook | 4 d |
| **Total (without billing)** | | **≈ 10 dev-days** |

**Acceptance criteria**: changing a role's feature through the admin API changes behaviour for its users within 60 s without a deploy; no endpoint can create the first admin; every admin action is in the audit log; all gated endpoints return consistent localized 403 codes.
