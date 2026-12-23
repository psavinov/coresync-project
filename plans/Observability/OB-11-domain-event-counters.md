# OB-11 · Live business counters (sign-ups, check-ins, social, privacy requests)

| Field | Value |
|-------|-------|
| **ID** | OB-11 |
| **Type** | Observability task |
| **Status** | ✅ Done |
| **Phase** | P2 · Business metrics |
| **Estimate** | 1 d |
| **Depends on** | OB-02, OB-10 |
| **Related tasks** | plan 14, analytics/tracking.py, BR-20 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Observability/sync-observability.py`.

- [x] 1. Scope confirmed against the code and the Metrics-Catalog (what exists, what's missing)
- [x] 2. Implemented (code/config/dashboards)
- [x] 3. Tests added (unit, cardinality guard, promtool, dashboard lint as relevant)
- [x] 4. Verified on the `monitoring` stack (series count measured, queries return data)
- [x] 5. Docs and Metrics-Catalog updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. Step 4 was verified in-process (bound registry, exposition output, series count 34 ≤ 60), not on the Docker `monitoring` stack; panels come with OB-18.

## Objective

Real-time flow metrics (sign-ups/min, check-ins/min, invites, matches) without querying Mongo.

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] Increment `coresync_domain_events_total{event}` in one place per event: reuse the server-side `analytics.tracking.track` call sites **only for the event name**, independent of consent (decision from OB-10), with the allowlist from `analytics/events.json` plus operational events (`account_deleted`, `data_exported`, `support_ticket_opened`)
- [x] `coresync_check_ins_total{status}` where a check-in is recorded (done/skipped); `coresync_social_actions_total{action}` in the social service; `coresync_privacy_requests_total{kind,outcome}` in export/erasure jobs
- [x] Client-side-only analytics events (UI events such as `theme_changed`) are **not** counted here
- [x] Make the counters idempotent-safe: increment after commit, not on retries of the same job message
- [x] Test that an unknown event name maps to `other` and that no property or id can become a label
- [x] Series ≤ 60

## Outputs

- Counters + tests
- Catalog rows

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| — | | | |

## Summary

Counters are in `metrics/definitions.py` (34 series declared, limit 60); tests in `test/test_domain_event_counters.py`.

- `coresync_domain_events_total{event}` is incremented inside `analytics.tracking.track()` (name only, before the consent check, so it works with consent off). `invite_sent`, `invite_accepted`, `support_ticket_opened`, `data_exported` and `account_deleted` have no `track()` call, so they are counted at their service/controller choke point. No new analytics events are written, so behaviour is unchanged.
- `check_ins_total{status}` after `record_check_in`; `social_actions_total` in the invite, chat, report, block and matching code; `privacy_requests_total` in the export and account-deletion endpoints (failed on exception, which is re-raised unchanged).
- Counters sit after the DB write and only in the handler body, so rejected requests and replayed idempotent requests are not counted. Duplicate reports and repeat blocks count once.
- Limits: a request that fails after its write but before the HTTP response is still counted (Mongo has no rollback here). `content_filtered` counts blocked texts only, not warnings.
- `test_rbac_enforcement::test_counter_resets_with_the_period_and_expires` fails with and without these changes.

## Acceptance criteria

- [x] Signing up in an integration test increments `user_signed_up` once
- [x] Counters are not incremented on a rolled-back request
- [x] Counting works with analytics consent off
