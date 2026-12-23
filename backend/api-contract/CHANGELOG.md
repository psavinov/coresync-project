# API changelog

Changes to the public `/api/v1` contract. `make api-diff` (I-15.03) compares the current spec with
`backend/api-contract/openapi.snapshot.json` and fails on any breaking change that isn't acknowledged here under
**Unreleased**, one line per change in the form it prints:

    - BREAKING: <change id> <METHOD> <path> — why, and what clients should do

Prefer additive changes (new optional fields, new endpoints); see [versioning.md](../../docs/api/versioning.md). After a release,
move the Unreleased entries under the release and run `make api-snapshot` to make the current spec the baseline.

## Unreleased

- Two plans (I-07.15): `advanced` is retired; its holders have `premium` (migration 0073). `GET /billing/plans` lists one paid plan,
  `POST /billing/checkout-session` takes only `plan: "premium"`, upgrade hints name `premium`. Old subscriptions keep their `amount`.
- Experiments removed (I-14.18): `/admin/experiments…` and `POST /me/experiments/<key>/exposure` are gone; nothing used them.
- Browser notifications (I-11.15): `GET /push/config` (`{enabled, public_key}`); `POST /users/<id>/devices` takes `platform: "web"` with the
  push endpoint as `token` and `keys {p256dh, auth}` (409 `PUSH_UNAVAILABLE` when off, 400 for an unknown push service).
- Report algorithm 3.0 (I-02.26): effort is minutes (`by_value.*.inputs.planned|done`), done ¾ and planned ¼. Saved reports keep their
  `algorithm_version` and numbers. `reports/compare` and `reports/why` have `same_algorithm`; when false, `alignment.delta` is null and
  the first reason is `CALCULATION_CHANGED`. `previous` / `next` of a saved report carry `algorithm_version`.
- Goals in numbers (I-04.33): `goals.measure {unit, min, mid, max}` (growing, at least one), `actions.progress_amount` (default 1,
  copied to each new check-in as `amount`), `GET …/goal-progress` → `{goals: {id: {total, reached}}}`. Additive.
- Actions without a goal (I-04.32): `goal_id` is optional on create; without it `value_id` is required and the action belongs to the
  value (`goal_id` is null or missing in answers and check-ins). Report moves may have `goal_id: null`; quick add answers `value_id`. Clients
  that open an action's goal must handle null.
- Weekdays (I-04.31): weekly and bi-weekly actions take `weekdays` (0 = Monday … 6 = Sunday); without it the start date's weekday
  counts, as before. Every other week counts from the Monday of the start week. Additive.
- Pauses (I-04.30): `POST /users/<id>/actions/<id>/pause {until?}` and `…/resume`, `POST /users/<id>/pause {until?}` and
  `…/resume` for everything; actions carry `pauses [{from, until, source}]`, the user `paused`. `PATCH
  …/actions/<id>/notifications {mode: 2}` now pauses the action (same answer). Additive.
- Catch up (I-04.29): `GET /users/<id>/missed-occurrences` items also carry `repeat`, `start_date`, `duration_minutes`. Additive.
- Open-ended repeats (I-04.28): actions take `duration_minutes` (1–1440); `end_date` of a repeating action is only its last
  day and optional. An end time inside `end_date` is still understood while `duration_minutes` is missing. New read-only
  `pauses` and `POST /users/<id>/actions/<id>/renew`. All additive.
- Google Calendar export removed (I-15.15): `google` is gone from actions; still accepted in bodies and ignored. The
  plan feature `actions.google_calendar` is gone from `/me/entitlements`. Use the calendar feed (`/users/<id>/calendar-feed`).
- Check-ins (I-16.15): `POST …/actions/<id>/logs` takes an optional `reason` (`time`, `energy`, `forgot`, `plans_changed`, `motivation`, `other`; kept for skips only) next to `note`; logs carry `reason`, `reason_inferred`, `reason_score`; a note that reads like a crisis adds `support` (the resources card) to the answer.
- AI coaching v2 (plans/16-ai-coach-v2.md): `GET /api/v1/users/<id>/ai/reschedule` (I-16.13), `GET …/ai/slip-risk` (I-16.14), `GET …/ai/reflection` (I-16.15), `POST …/ai/quick-add` (I-16.16, every plan, no AI opt-in), `PUT|DELETE
  …/ai/drafts/<use_case>/<action_id>/dismiss`; plan feature `ai.coaching` (403 `FEATURE_NOT_AVAILABLE` on Free) and
  rollout flag `ai_coaching` (404 while off). All additive.
- Native-app token endpoint `POST /api/v1/auth/token` (I-15.09), calendar feed (I-15.08), `If-Match` on value/goal/
  action updates (I-15.06), `Idempotency-Key` on creates (I-15.05). All additive.
- Device registration (I-15.10), `GET /api/v1/app-config` (I-15.11), outgoing webhooks `/users/<id>/webhooks`
  (I-15.13, Premium), CSV/JSON import `/users/<id>/import` and `/import/templates/<name>` (I-15.14). All additive.
- AI drafts (plans/16): `POST /api/v1/users/<id>/ai/report-explanation` (I-16.08), `GET …/ai/weekly-summary`
  (I-16.09), `POST …/ai/goal-sharpening` (I-16.06), `ai` / `ai_blocked` on goal suggestions (I-16.07); consent kind `ai_suggestions` (I-16.05); new error codes `AI_DISABLED`, `AI_OPT_IN_REQUIRED`, `AI_UNAVAILABLE`. All additive.
- `POST /api/v1/auth/reset/check {token}` (B-063): read-only check of a password-reset link before the form is
  shown; 200 `{valid: true}` or 400 `INVALID_LINK`. Additive.
- Private beta (2026-12-15): `GET /billing/plans` gains `enabled` and lists every plan with its prices before the Stripe
  sync; checkout and portal answer 503 `BILLING_DISABLED` while `BILLING_ENABLED` is off (E-10). `GET /signup/options`
  `{invite_required}` and an optional `invite_code` on `POST /users`, refused with 403 `INVITE_REQUIRED` or 400
  `INVITE_INVALID` while sign-up is invite-only (BR-19). `GET /version` (unversioned, like `/health/*`) and `version`
  in `/health/live` (BR-04). The social endpoints (matches, invites, contacts, conversations, badge) answer 404
  `SOCIAL_OFF` while the `social` rollout flag is off for the user (BR-17): clients already hide them on that flag. All
  additive.
- "Remember me" (I-05.22): optional `remember` on `POST /api/v1/auth/login` (JSON body next to the Basic credentials),
  `/auth/google` and `/auth/passkey`. `false` = refresh cookie without Max-Age and a 12 h session; omitted or `true` =
  the 168 h session as before. The MFA step keeps the first step's choice. Native apps (`/auth/token`) are unaffected.
  Additive.
- `FEATURE_NOT_AVAILABLE` `message` names the feature and the plan that has it, e.g. "Webhooks: available on
  Premium." (B-079). Code, `feature` and `upgrade` are unchanged; clients should keep keying on `code`.
- BREAKING: request-property-const-added POST /api/v1/billing/checkout-session — `advanced` is retired (I-07.15); send `premium`
- BREAKING: request-property-enum-value-removed POST /api/v1/billing/checkout-session — `advanced` is retired (I-07.15); send `premium`
- BREAKING: request-property-enum-value-removed POST /api/v1/billing/checkout-session — `advanced` is retired (I-07.15); send `premium`
- BREAKING: api-path-removed-without-deprecation POST /api/v1/me/experiments/{key}/exposure — experiments are removed (I-14.18); no client used it, stop calling it
- BREAKING: response-property-became-nullable POST /api/v1/users/{user_id}/actions/batch — an action can belong to a value without a goal (I-04.32); handle null
- BREAKING: response-property-list-of-types-widened POST /api/v1/users/{user_id}/actions/batch — an action can belong to a value without a goal (I-04.32); handle null
- BREAKING: response-required-property-removed POST /api/v1/users/{user_id}/actions/batch — the Google Calendar export is removed (I-15.15); ignore the field
- BREAKING: response-property-became-nullable DELETE /api/v1/users/{user_id}/actions/{action_id} — an action can belong to a value without a goal (I-04.32); handle null
- BREAKING: response-property-list-of-types-widened DELETE /api/v1/users/{user_id}/actions/{action_id} — an action can belong to a value without a goal (I-04.32); handle null
- BREAKING: response-required-property-removed DELETE /api/v1/users/{user_id}/actions/{action_id} — the Google Calendar export is removed (I-15.15); ignore the field
- BREAKING: response-property-became-nullable PATCH /api/v1/users/{user_id}/actions/{action_id} — an action can belong to a value without a goal (I-04.32); handle null
- BREAKING: response-property-list-of-types-widened PATCH /api/v1/users/{user_id}/actions/{action_id} — an action can belong to a value without a goal (I-04.32); handle null
- BREAKING: response-required-property-removed PATCH /api/v1/users/{user_id}/actions/{action_id} — the Google Calendar export is removed (I-15.15); ignore the field
- BREAKING: response-property-became-nullable POST /api/v1/users/{user_id}/actions/{action_id}/archive — an action can belong to a value without a goal (I-04.32); handle null
- BREAKING: response-property-list-of-types-widened POST /api/v1/users/{user_id}/actions/{action_id}/archive — an action can belong to a value without a goal (I-04.32); handle null
- BREAKING: response-required-property-removed POST /api/v1/users/{user_id}/actions/{action_id}/archive — the Google Calendar export is removed (I-15.15); ignore the field
- BREAKING: response-property-became-nullable POST /api/v1/users/{user_id}/actions/{action_id}/logs — an action can belong to a value without a goal (I-04.32); handle null
- BREAKING: response-property-list-of-types-widened POST /api/v1/users/{user_id}/actions/{action_id}/logs — an action can belong to a value without a goal (I-04.32); handle null
- BREAKING: response-property-became-nullable POST /api/v1/users/{user_id}/actions/{action_id}/restore — an action can belong to a value without a goal (I-04.32); handle null
- BREAKING: response-property-list-of-types-widened POST /api/v1/users/{user_id}/actions/{action_id}/restore — an action can belong to a value without a goal (I-04.32); handle null
- BREAKING: response-required-property-removed POST /api/v1/users/{user_id}/actions/{action_id}/restore — the Google Calendar export is removed (I-15.15); ignore the field

## 2026-12-05 — baseline

First committed snapshot (I-15.03).
