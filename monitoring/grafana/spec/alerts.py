"""90 Alerts: firing now, history, burn rates, error budget (OB-17)."""
from build_dashboards import Dashboard, stat, table, text, ts

alerts = Dashboard(
    "alerts-and-slos", "Alerts and SLOs", "90-alerts", runbook="docs/observability/alerts.md", annotations=False, tags=("slo",),
    description="What is firing, whether alerts still reach us, and the SLOs. Rules: monitoring/alerts.yml.",
    panels=[
        stat("Firing now", 'count(ALERTS{alertstate="firing",alertname!="Watchdog"}) or vector(0)', "short", "zero_ok", "Alerts firing (the always-on Watchdog is excluded)."),
        stat("Critical firing", 'count(ALERTS{alertstate="firing",severity="critical"}) or vector(0)', "short", "zero_ok", "Critical alerts firing."),
        stat("Notification failures (1 h)", "sum(increase(alertmanager_notifications_failed_total[1h])) or vector(0)", "short", "zero_ok", "Alertmanager failed to send mail: alerts fire but do not arrive."),
        stat("Watchdog", 'count(ALERTS{alertname="Watchdog",alertstate="firing"}) or vector(0)', "short", "up", "1 while the alerting pipeline works; the external dead-man check pages when it stops.", mappings={"1": "OK", "0": "MISSING"}),
        stat("Availability (30 d)", "1 - coresync:http_errors:ratio_avg30d", "percentunit", "slo", "Non-5xx share against 99.5 % (no data until history exists).", decimals=3),
        stat("Error budget left", "1 - coresync:http_errors:ratio_avg30d{service=\"api\"} / 0.005", "percentunit", [(None, "red"), (0.25, "orange"), (0.5, "green")],
             "Share of the 30-day error budget (0.5 %) still unspent.", decimals=0),
        table("Firing alerts", 'ALERTS{alertstate="firing"}', "short", "Alerts firing now (labels from the rule).", {"alertname": "alert", "severity": "severity", "Value": "firing"}, w=24, sort="severity"),
        ts("Burn rate (5xx ratio / 0.5 % budget)", [('coresync:http_errors:ratio_rate1h{service="api"} / 0.005', "1 h"), ('coresync:http_errors:ratio_rate6h{service="api"} / 0.005', "6 h")], "short",
           "1 = spending the budget exactly on schedule; the alerts fire at 14.4 (1 h) and 6 (6 h).", line=[(None, "green"), (6, "orange"), (14.4, "red")]),
        ts("API p95 vs the 300 ms SLO", [('coresync:http_request_duration_seconds:p95_5m{service="api"}', "p95")], "s", "Latency SLO: p95 below 300 ms.", line="latency"),
        ts("Alerts firing by severity", [('count by (severity) (ALERTS{alertstate="firing",alertname!="Watchdog"})', "{{severity}}")], "short", "Number of alerts firing over time (use 30 d for the history).", stack=True),
        ts("Periodic jobs overdue", [('count(ALERTS{alertname="JobOverdue",alertstate="firing"})', "overdue"), ("max(coresync:job_last_success_age_seconds) / 3600", "oldest success (h)")], "short",
           "Job-freshness SLO: jobs within three runs."),
        ts("Alertmanager notifications", [("sum by (integration) (increase(alertmanager_notifications_total[$__rate_interval]))", "{{integration}} sent"),
                                          ("sum by (integration) (increase(alertmanager_notifications_failed_total[$__rate_interval]))", "{{integration}} failed")], "short", bars=True),
    ])

DASHBOARDS = [alerts]
