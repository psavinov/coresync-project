# SR-06 · Authorization: RBAC, object-level access (IDOR), admin surface

| Field | Value |
|-------|-------|
| **ID** | SR-06 |
| **Type** | Review |
| **Status** | ✅ Done |
| **Phase** | P1 · Identity & access |
| **Estimate** | 1.5 d |
| **Depends on** | SR-01 |
| **Standards** | ASVS V8 (authorization), OWASP API Top 10 API1/API3/API5 |
| **Related tasks** | plan 07, I-13.05, B-017, B-027 |
| **Owner** | Claude (review pass) |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Scope confirmed: code paths, routes and data listed
- [x] 2. Review checklist walked (every item ticked or marked N/A with a reason)
- [x] 3. Suspected issues verified (PoC, test or config evidence)
- [x] 4. Findings filed as `Findings/SF-NNN-*.md` and listed below
- [x] 5. Summary written, outputs saved, review marked ✅

### Resume notes

- Done. Matrix test added (`backend/test/test_authz_matrix.py`); no findings.

## Objective

Every route checks both *who may call it* and *whose object it touches*; no field-level leaks or mass assignment.

## Scope

**In:**

- All routes from the SR-01 inventory, incl. admin, moderator, support, social, billing, AI, export, SSE channels

**Out:** see README rules of engagement.

## Review checklist

- [x] Build an authorization matrix: route × role (anon, user, other user, premium, moderator, admin) → expected result → see Summary; 211 method+path pairs from `inventory/routes.md`
- [x] Automate the matrix as a test that iterates the router (extend `test_asvs_gaps.py` approach) so new routes fail closed → `test_authz_matrix.py`: every endpoint is in `PUBLIC` (with a reason) or must 401 to anonymous and to a garbage token; staff routes: plain user (even with MFA) 403 everywhere, moderator passes only the 4 moderation endpoints, admin passes all, password-only or stale (>15 min) staff token 401 everywhere. Mutation-checked (dropping `ping` from `PUBLIC` fails). Path-id ≠ subject → 403 stays in `test_asvs_gaps.py`
- [x] IDOR: every id in path/query/body/JSON (incl. nested and batch) checked against the caller (B-027 regression) → `token_required`/`requires_recent_auth` 403 path `user_id` ≠ `sub`; every sub-resource lookup filters `{"_id": …, "user_id": user_id}` (goals, actions, values, logs, webhooks, deliveries, devices, passkeys, sessions, reports); body references (`goal_id`, `value_id`, `parent_goal_id`) via `body_id` + owner filter, batch actions check each item (`_prepare_action`); social ids are per-viewer HMAC refs (`social/refs.py`) or filtered by participant (`chat.py:86`, `contacts.py:83`, `invites.py:204/280`, `blocking.py:46`). Unfiltered `find_one({"_id"})` calls only re-read a document already owner-checked in the same handler
- [x] Mass assignment / BOPLA: user-writable fields allowlisted (role, plan, verified flags, owner ids, consent timestamps can't be set by the client) → pydantic `*Update` models list writable fields, unknown keys dropped (default `extra=ignore`, `Profile` is `extra=forbid`); `create_body` strips `_id/id/user_id/create_date/last_modified_date/version`; `email_verified`, `token_version`, `analytics_consent`, `ai_opt_in`, roles, `social_suspended_until` not in any user model; email change needs a link + re-auth. `date_of_birth` stays user-editable (self-declared age gate, by design; SR-10)
- [x] Excessive data exposure: responses don't include other users' emails, DOB, internal flags, hashes, tokens → `User.to_json` excludes `password`, `token_version`; other people only via `anonymous_card` (no id, coarse city), `contact_view` (display name, handle, avatar, pronouns, shared signals) after mutual acceptance; block list shows handle/alias only; admin views (`admin_view`) carry no email
- [x] Social: blocked/hidden users, visibility settings and matching consent respected in every list, search, SSE event and notification → discover re-applies `see_decision` per page and purges stale pairs; invites/chat refuse with 404 (indistinguishable); chat send needs `can_message` (active contact, not blocked, not suspended); candidates only `social.discoverable` (dropped on consent withdrawal). Deep dive in SR-12
- [x] Role-based limits (history limits by role, premium features) enforced server-side, not just in UI → `requires_feature` / `check_limit` / `uses_quota` (`rbac/decorators.py`), tested by `test_rbac_enforcement.py`, `test_rbac_gating.py`, `test_rbac_wiring.py`; SPA only mirrors `/me/entitlements`
- [x] Admin: MFA + recency + IP allowlist + audit on every admin route; admin can't escalate self; audit log tamper-resistant → `admin_required` (IP allowlist → token → feature → MFA claim → 15-min login → per-staff rate limit → `admin.call` audit for every call) on all 54 staff routes (matrix test); can't revoke own admin / last admin; staff roles only for verified emails; default role can't be a staff role. Audit is insert-only in code, no id/PII, IP keyed-hashed; DB-level immutability (separate Mongo role) is SR-19/SR-20 territory. Staff session termination gap already filed (SF-005)
- [x] SSE/events: a user can't subscribe to another user's channel → `/events/stream` takes no channel parameter: stream is bound to the token's `sub` + `sid`, replay filters `user_id`; `Last-Event-ID` is compared as a string
- [x] Feature flags: server enforces flag-gated features; flag evaluation doesn't leak other users' targeting → `/me/entitlements` returns `{key: value}` only (`flags.evaluate_all`), no rules/cohorts; the only server-relevant flag (AI) is enforced in `ai/access.py`; the SPA's only `useFlag` is an onboarding UI toggle; paid features use RBAC, not flags

## Method & tools

matrix test (pytest), Burp Autorize-style replay with two accounts

## Outputs

- Authorization matrix: Summary below · automated test: `backend/test/test_authz_matrix.py` (+ `test_asvs_gaps.py`)
- Findings filed: none

## Findings

| ID | Finding | Severity | Status |
|----|---------|----------|--------|
| — | No new findings (staff session termination already SF-005) | — | — |

## Summary

**Matrix** (expected = enforced; verified by the tests named)

| Route group (count) | anon | user | other user | premium | moderator | admin |
|---|---|---|---|---|---|---|
| Public (37 endpoints, `PUBLIC` in the test) | ✔ (rate-limited / URL or body token) | ✔ | ✔ | ✔ | ✔ | ✔ |
| `/users/<user_id>/…` (120) | 401 | ✔ own | 403 | ✔ own, more limits | ✔ own | ✔ own |
| Paid features under `/users/…` and `/social/*` | 401 | 403 `FEATURE_NOT_AVAILABLE` / `LIMIT_REACHED` | — | ✔ | per plan | per plan |
| `/social/*` (non-staff) | 401 | ✔ if `social.enabled` + eligible; objects via refs/participant filters | 404 | ✔ | ✔ | ✔ |
| `/api/v1/admin/social/*`, `…/users/<id>/suspend` (4) | 401 | 403 | 403 | 403 | ✔ (MFA + 15 min) | ✔ (MFA + 15 min) |
| other `/api/v1/admin/*` (50) | 401 | 403 | 403 | 403 | 403 | ✔ (MFA + 15 min) |
| `/events/stream` | 401 | own stream only | — | — | — | — |

**Solid:** one choke point per class (`token_required` path check, `admin_required`), owner filter on every
sub-resource query, allowlisted update models, opaque per-viewer social refs, audited staff calls.

**Added:** the router-wide matrix test, so a new unauthenticated route or a mis-gated staff route fails CI.

**Uncertain / elsewhere:** audit-log immutability at DB level (SR-19/20); social edge cases in depth (SR-12);
self-declared DOB (SR-10). Pre-existing unrelated test failure on `main`: `test_ai_module.py::test_same_input_is_cached_for_24_hours`.

## Acceptance criteria

- [x] Every checklist item is ticked or N/A with a reason
- [x] Every confirmed issue has an SF file; no finding lives only in notes
- [x] Outputs saved and linked above
