"""Periodic job scheduler (plans/11 I-12.08): `python -m jobs.scheduler` (run from backend/src).

Declare periodic jobs in PERIODIC_JOBS as (actor, APScheduler cron kwargs). Each tick
takes a Redis lock keyed by job + fire time, so several scheduler replicas never
enqueue the same tick twice. Per-user schedules (e.g. "Sunday 18:00 local") don't go
here; they use the `next_run_at` pattern (I-12.09).
"""
import datetime
import logging
import os
import time

import metrics

from jobs import (ai, analytics, archive, billing, bounces, delivery, derived, digests, enqueue, maintenance, matching, reminders,
                  report_retention,
                  retention, suggestions, support_mailbox, webhooks, weekly_reports)

log = logging.getLogger("jobs.scheduler")

PERIODIC_JOBS = [
    (maintenance.worker_heartbeat, {"minute": "*/5"}),
    (archive.purge_archived, {"hour": 3, "minute": 30}),   # I-04.05: daily, 30 days after archiving
    (maintenance.check_consistency, {"hour": 4, "minute": 50}),   # BR-03: broken references → error group
    (bounces.read_bounce_mailbox, {"minute": "*/5"}),       # I-11.10: no-op without BOUNCE_IMAP_HOST
    (support_mailbox.read_support_mailbox, {"minute": "*/5"}),   # I-11.13: no-op without SUPPORT_IMAP_HOST
    (derived.recompute_due_profiles, {"minute": "*"}),              # I-05.20: debounced after edits
    (derived.recompute_all_profiles, {"hour": 3, "minute": 10}),    # I-05.20: birthdays, broken streaks
    (matching.recompute_due_matches, {"minute": "*"}),              # I-06.08: opt-ins, debounced edits
    (matching.recompute_active_matches, {"hour": 3, "minute": 40}), # I-06.08: active users, after derived
    (matching.expire_social_invites, {"minute": "*/15"}),         # I-06.13: 14-day invite expiry + cooldown
    (matching.purge_social_messages, {"hour": 4, "minute": 30}),   # I-06.24: 90 days after a contact ends
    (reminders.send_due_reminders, {"minute": "*"}),        # I-08.12: due reminders → inbox
    (delivery.route_notifications, {"minute": "*"}),        # I-11.07: inbox → email / push
    (weekly_reports.dispatch_weekly_reports, {"minute": "*/5"}),     # I-02.21: Sunday 18:00 local
    (weekly_reports.sync_weekly_report_schedules, {"hour": 2, "minute": 15}),
    (digests.dispatch_digests, {"minute": "*/5"}),          # I-11.08: 08:00 daily / Sunday 18:00 weekly local
    (digests.sync_digest_schedules, {"hour": 2, "minute": 30}),
    (digests.dispatch_morning_summaries, {"minute": "*"}),  # I-08.21: the user's own HH:MM
    (digests.sync_morning_summary_schedules, {"hour": 2, "minute": 45}),
    (retention.apply_retention, {"hour": 4, "minute": 0}),       # I-13.12
    (report_retention.apply_report_retention, {"hour": 4, "minute": 20}),   # I-02.20
    (suggestions.update_suggestion_popularity, {"hour": 3, "minute": 45}),   # I-03.10
    (ai.refresh_slip_risk_priors, {"day_of_week": "mon", "hour": 3, "minute": 50}),   # I-16.14: weekly, aggregates
    (suggestions.refresh_suggestion_embeddings, {"minute": 20}),   # I-03.18: hourly; no-op unless embeddings are on
    (analytics.aggregate_metrics_daily, {"hour": 1, "minute": 10}),   # I-14.06: last 32 days
    (analytics.aggregate_metrics_today, {"minute": 5}),             # I-14.06: hourly, today
    (analytics.aggregate_plan_stats, {"minute": 35}),               # OB-12: hourly, read by the business exporter
    (webhooks.sweep_webhook_deliveries, {"minute": "*"}),         # I-15.13: due retries, missed sends
    (billing.sweep_billing_events, {"minute": "*/5"}),            # plan 10: Stripe events whose job never finished
    (billing.reconcile_billing, {"hour": 5, "minute": 10}),        # E-10.10: Stripe subscriptions vs roles
]


def tick(actor, fire_key, redis_client=None, lock_seconds=300):
    """Enqueue `actor` for this tick unless another scheduler already did."""
    try:
        try:
            lost = redis_client is not None and not redis_client.set(f"schedlock:{actor.actor_name}:{fire_key}", "1",
                                                                      nx=True, ex=lock_seconds)
        except Exception:
            metrics.count("redis_errors_total", component="lock")
            raise
        metrics.set_gauge("scheduler_last_tick_timestamp_seconds", time.time())      # alive, even if a peer won the lock
        if lost:
            return False
        enqueue(actor, idempotency_key=f"periodic:{fire_key}")
    except Exception:       # OB-04: a Redis outage stops periodic work; count it before JobOverdue fires
        metrics.count("scheduler_enqueue_failures_total")
        raise
    return True


def build_scheduler(redis_client=None):
    from apscheduler.schedulers.blocking import BlockingScheduler
    from apscheduler.triggers.cron import CronTrigger
    scheduler = BlockingScheduler(timezone="UTC")
    for actor, cron in PERIODIC_JOBS:
        trigger = CronTrigger(**cron, timezone="UTC")

        def fire(actor=actor):
            key = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M")
            if tick(actor, key, redis_client):
                log.info("enqueued %s for %s", actor.actor_name, key)
        scheduler.add_job(fire, trigger, id=actor.actor_name, coalesce=True, max_instances=1)
    return scheduler


def main():
    logging.basicConfig(level=logging.INFO)
    if metrics.enabled_by_env():            # OB-04: the scheduler serves its own /metrics (no Flask app here)
        os.environ.setdefault("METRICS_SERVICE", "scheduler")
        metrics.bind(service="scheduler")
        metrics.serve(int(os.environ.get("SCHEDULER_METRICS_PORT", "9194")))
    redis_url = os.environ.get("REDIS_URL")
    client = None
    if redis_url:
        import redis
        client = redis.Redis.from_url(redis_url, socket_timeout=5, socket_connect_timeout=5)   # BR-02
    build_scheduler(client).start()


if __name__ == "__main__":  # pragma: no cover
    main()
