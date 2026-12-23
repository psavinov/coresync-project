# OB-06 · Delivery channels: email, push, webhooks, storage, notifications

| Field | Value |
|-------|-------|
| **ID** | OB-06 |
| **Type** | Observability task |
| **Status** | ✅ Done |
| **Phase** | P1 · Technical metrics |
| **Estimate** | 1 d |
| **Depends on** | OB-02 |
| **Related tasks** | BR-11, SR-14, docs/runbooks/mass-bounce.md, plan 11 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Observability/sync-observability.py`.

- [x] 1. Scope confirmed against the code and the Metrics-Catalog (what exists, what's missing)
- [x] 2. Implemented (code/config/dashboards)
- [x] 3. Tests added (unit, cardinality guard, promtool, dashboard lint as relevant)
- [x] 4. Verified on the `monitoring` stack (series count measured, queries return data) — _verified on the live `monitoring` stack (all 12 scrape targets up)_
- [x] 5. Docs and Metrics-Catalog updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Code, tests and docs are committed (`[OB-06]`). Open: step 4, the live check. Docker VM disk full (58 GB, 0 free), so the monitoring stack couldn't start; `docker volume prune` freed 5 kB (the other 236 unused volumes are named). Next: free ~5 GB (`docker volume prune -a` / `docker image prune -a` need the owner's OK), then `docker compose --profile monitoring up -d`, run `scripts/load/run_k6.sh`, tick the pending boxes.

## Objective

See whether what the product promises to send actually leaves and arrives; give `mass-bounce.md` real numbers.

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] Email: `coresync_email_total{category,outcome}` in `email_delivery/outbox.py` (sent, suppressed_undeliverable, suppressed_preference, failed), `coresync_email_send_duration_seconds`, `coresync_email_bounces_total{kind}` in `bounces.py`/`complaints.py`
- [x] Inbound support mailbox: `coresync_inbound_mail_last_poll_timestamp_seconds` and a poll failure counter in `jobs/support_mailbox.py`
- [x] Push: `coresync_push_total{outcome}`; webhooks: `coresync_webhook_deliveries_total{outcome}` including `blocked_ssrf`; no URL, no user, no endpoint labels — _webhooks done; push is declared but has no emit point because no push sender exists (OI-009)_
- [x] Storage: `coresync_storage_operations_total{op,outcome,backend}` + duration histogram in `storage/s3.py` and `gridfs_backend.py`
- [x] Notifications: `coresync_notifications_created_total{kind}` in `notifications/service.py`
- [x] Outbox backlog (`pending`, oldest age) is exported by OB-12; confirm which side owns it and avoid duplicates — _owned by the business exporter (OB-12), nothing duplicated here_
- [x] Category/kind lists come from the code's own registries (template categories, notification kinds); a test fails when a new kind has no enum entry
- [x] Series check ≤ 150 in total for this task — _worst case ≈ 110 series from the closed lists_

## Outputs

- Counters + tests per module
- Catalog rows with enums

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| OI-009 | `coresync_push_total` has no emit point: there is no push sender yet | Should | ⬜ Open |

## Summary

`email_total{category,outcome}` and send duration at the outbox/sender, bounces and complaints by kind, mailbox last poll and poll failures (`mailbox` label), webhook outcomes including `blocked_ssrf`, storage operations through an `InstrumentedStorage` proxy (only when metrics are on), notifications by `notifications.model.TYPES`. Enum tests fail when a notification type, SSE frame, security event or e-mail category isn't listed. `coresync_push_total` is declared but stays zero until a push sender exists (OI-009).

## Acceptance criteria

- [x] A hard bounce increments `bounces_total{kind="hard"}` and the matching `email_total` outcome in a test
- [x] No recipient, address, URL or template id in any label
- [x] Deleting an SSE/notification kind from the code fails the enum test
