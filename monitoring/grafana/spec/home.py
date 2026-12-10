"""00 Start here: Admin home (OB-15 skeleton, OB-16 final). One tile per area, each links to its dashboard."""
from build_dashboards import Dashboard, stat, text

DASHBOARDS = [Dashboard(
    "admin-home", "Admin home", "00-start-here", description="One tile per area; click a tile to open its dashboard.",
    refresh="30s", range="now-6h", annotations=False, tags=("home",),
    panels=[
        stat("Platform: 5xx ratio", 'coresync:http_errors:ratio_rate5m{service="api"} or vector(0)', "percentunit", "err_ratio",
             "Share of API requests answered with 5xx, last 5 minutes (alert at 5 %).", link="service-health", decimals=2),
        stat("Jobs: ready backlog", 'sum(coresync_jobs_queue_depth{state="ready"}) or vector(0)', "short", [(None, "green"), (100, "orange"), (500, "red")],
             "Jobs waiting in all queues (alert at 500 for 10 minutes).", link="background-jobs"),
        stat("Data stores", 'min(mongodb_up) * min(redis_up) or vector(0)', "short", "up", "Mongo and Redis both answer the exporters.",
             link="data-stores", mappings={"1": "OK", "0": "DOWN"}),
        stat("Delivery: hard bounces 24 h", 'sum(increase(coresync_email_bounces_total{kind="hard"}[24h])) or vector(0)', "short", "any_warn",
             "Hard email bounces in 24 hours.", link="email-deliverability"),
        stat("Security: failed logins 1 h", 'sum(increase(coresync_security_events_total{event="login_failed"}[1h])) or vector(0)', "short",
             [(None, "green"), (50, "orange"), (500, "red")], "Failed sign-ins in the last hour.", link="auth-and-abuse"),
        stat("Product: DAU (last full day)", 'coresync_kpi{kpi="dau"}', "short", None,
             "Daily active users of the last complete UTC day (hidden when fewer than 5).", link="growth-and-activation"),
        stat("Alerts firing", 'count(ALERTS{alertstate="firing",alertname!="Watchdog"}) or vector(0)', "short", "zero_ok",
             "Alerts firing now (the always-on Watchdog is excluded).", link="alerts-and-slos"),
        text("Runbooks", "**On call:** [job backlog](docs/runbooks/job-backlog.md) · [mongo](docs/runbooks/mongo.md) · "
             "[redis](docs/runbooks/redis.md) · [mass bounce](docs/runbooks/mass-bounce.md) · [security incident](docs/runbooks/security-incident.md) · "
             "[backup](docs/runbooks/backup-restore.md) · [tls](docs/runbooks/tls-cert.md) · [ai cost](docs/runbooks/ai-cost.md) · "
             "[host and edge](docs/runbooks/edge-host.md)\n\nThe paths are relative to the repository (`docs/runbooks/`). Alert list: `docs/observability/alerts.md`.", w=24, h=4),
    ])]
