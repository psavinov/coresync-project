"""20 Delivery (ops): mail, push, webhooks, storage (OB-17)."""
from build_dashboards import Dashboard, stat, table, text, ts

email = Dashboard(
    "email-deliverability", "Email deliverability", "20-delivery", runbook="docs/runbooks/mass-bounce.md", annotations=True,
    description="Is our mail leaving and arriving? Thresholds from the runbook mass-bounce.md and the alerts.",
    panels=[
        stat("Sent (24 h)", 'sum(increase(coresync_email_total{outcome="sent"}[24h])) or vector(0)', "short", None, "Emails accepted by the relay in 24 hours."),
        stat("Hard-bounce ratio (1 h)", 'sum(increase(coresync_email_bounces_total{kind="hard"}[1h])) / sum(increase(coresync_email_total{outcome="sent"}[1h])) or vector(0)',
             "percentunit", [(None, "green"), (0.02, "orange"), (0.05, "red")], "Hard bounces over sent mail; alert EmailHardBounceRatio at 5 %.", decimals=2),
        stat("Complaint ratio (24 h)", 'sum(increase(coresync_email_bounces_total{kind="complaint"}[24h])) / sum(increase(coresync_email_total{outcome="sent"}[24h])) or vector(0)',
             "percentunit", [(None, "green"), (0.001, "orange"), (0.003, "red")], "Spam complaints over sent mail; alert at 0.3 %.", decimals=3),
        stat("Outbox pending", "coresync_email_outbox_pending", "short", [(None, "green"), (50, "orange"), (500, "red")], "Email deliveries not yet sent (pending, sending, failed)."),
        stat("Oldest unsent", "coresync_email_outbox_oldest_age_seconds", "s", "age_1h", "Age of the oldest email waiting; alert EmailOutboxStuck at 30 minutes."),
        stat("Mailbox read age (max)", "time() - min(coresync_inbound_mail_last_poll_timestamp_seconds)", "s", "age_1h",
             "Seconds since the least recently read inbound mailbox (bounce, support); no data when no mailbox is configured."),
        ts("Sent by category", [("sum by (category) (increase(coresync_email_total{outcome=\"sent\"}[$__rate_interval]))", "{{category}}")], "short", stack=True, bars=True),
        ts("Outcomes", [("sum by (outcome) (increase(coresync_email_total[$__rate_interval]))", "{{outcome}}")], "short",
           "Sent, failed and the two kinds of suppression (undeliverable address vs user preference).", stack=True, bars=True),
        ts("Bounces by kind", [("sum by (kind) (increase(coresync_email_bounces_total[$__rate_interval]))", "{{kind}}")], "short", stack=True, bars=True),
        ts("Relay send duration p95", [("histogram_quantile(0.95, sum by (le) (rate(coresync_email_send_duration_seconds_bucket[$__rate_interval])))", "p95")], "s",
           "Time the mail relay takes to accept a message."),
        ts("Outbox backlog", [("coresync_email_outbox_pending", "pending"), ("coresync_email_outbox_oldest_age_seconds", "oldest age (s)")], "short",
           "Unsent deliveries and the age of the oldest."),
        ts("Mailbox polls", [("sum by (mailbox) (increase(coresync_inbound_mail_poll_failures_total[$__rate_interval]))", "{{mailbox}} failures")], "short", bars=True,
           desc="Failed reads of the bounce and support mailboxes."),
    ])

push = Dashboard(
    "push-webhooks-storage", "Push, webhooks and storage", "20-delivery", runbook="docs/runbooks/job-backlog.md", annotations=True,
    description="Push notifications, outgoing webhooks and object storage.",
    panels=[
        stat("Push failure ratio (30 m)", 'sum(increase(coresync_push_total{outcome="failed"}[30m])) / sum(increase(coresync_push_total[30m])) or vector(0)', "percentunit",
             [(None, "green"), (0.1, "orange"), (0.3, "red")], "Failed pushes over all pushes; alert at 30 %.", decimals=1),
        stat("Webhook failure ratio (30 m)", 'sum(increase(coresync_webhook_deliveries_total{outcome=~"http_4xx|http_5xx|timeout"}[30m])) / sum(increase(coresync_webhook_deliveries_total{outcome!="disabled"}[30m])) or vector(0)',
             "percentunit", [(None, "green"), (0.2, "orange"), (0.5, "red")], "Failed webhook deliveries; alert at 50 %.", decimals=1),
        stat("Storage errors (1 h)", 'sum(increase(coresync_storage_operations_total{outcome="error"}[1h])) or vector(0)', "short", [(None, "green"), (1, "orange"), (5, "red")],
             "Failed object-storage operations."),
        stat("Storage p95", "histogram_quantile(0.95, sum by (le) (rate(coresync_storage_operation_duration_seconds_bucket[5m]))) or vector(0)", "s",
             [(None, "green"), (0.5, "orange"), (2, "red")], "95th percentile of object-storage operations."),
        ts("Push outcomes", [("sum by (outcome) (increase(coresync_push_total[$__rate_interval]))", "{{outcome}}")], "short", "Includes invalid tokens removed.", stack=True, bars=True),
        ts("Webhook outcomes", [("sum by (outcome) (increase(coresync_webhook_deliveries_total[$__rate_interval]))", "{{outcome}}")], "short",
           "By class; blocked_ssrf counts destinations refused by the SSRF guard.", stack=True, bars=True),
        ts("Storage operations", [("sum by (backend, op, outcome) (increase(coresync_storage_operations_total[$__rate_interval]))", "{{backend}} {{op}} {{outcome}}")], "short", "Object-storage operations by backend, operation and outcome.", stack=True, bars=True),
        ts("Storage latency p95", [("histogram_quantile(0.95, sum by (backend, le) (rate(coresync_storage_operation_duration_seconds_bucket[$__rate_interval])))", "{{backend}}")], "s", "95th percentile duration per storage backend."),
        ts("Notifications created by kind", [("sum by (kind) (increase(coresync_notifications_created_total[$__rate_interval]))", "{{kind}}")], "short", stack=True, bars=True),
    ])

DASHBOARDS = [email, push]
