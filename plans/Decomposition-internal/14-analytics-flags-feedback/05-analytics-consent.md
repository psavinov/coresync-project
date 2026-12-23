# I-14.05 · Analytics consent toggle (Settings › Privacy)

| Field | Value |
|-------|-------|
| **ID** | I-14.05 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-14.03, I-05.14 |
| **Source** | [`14-analytics-flags-feedback.md`](../../14-analytics-flags-feedback.md) §14.2 Consent |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Toggle recorded in `consents`
- [x] 2. Anonymous id unless consent; client respects it
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. Backend: an `analytics` consent mirrors `users.analytics_consent` (`auth/consents._apply`; `User.analytics_consent` in profile JSON, default false). `analytics.tracking.build_event` drops the user id unless consented → server events have `actor: null` (aggregates only). `POST /api/v1/events` uses the bearer token only if that user consented, else the per-session anonymous id.
- FE: Settings › **Privacy** tab (`components/PrivacySettings.js`, saves immediately via `consentAPICall`); `AuthContext` calls `setAnalyticsUser(token)` only when `profile.analytics_consent`; the batch client adds `Authorization` only then.
- Implication for I-14.06: retention/cohort metrics only cover consenting users; everything else is counts.

## Value

Users decide whether analytics may be tied to their account; default stays anonymous and aggregated.

## Acceptance criteria

- [x] Without consent, events carry no stable actor (`test_without_consent_events_carry_no_actor`, `test_signed_in_user_is_identified_only_with_consent`)

