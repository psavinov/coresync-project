"""10 Platform (ops): eight dashboards an on-call admin reads in 5 seconds each (OB-16). Thresholds = alert thresholds (STEPS)."""
from build_dashboards import Dashboard, stat, table, text, ts

API_REQ = 'coresync_http_request_duration_seconds_count{service="api"}'
NEIGHBOURS = ("service-health", "api-endpoints", "background-jobs", "live-notifications", "data-stores", "containers-and-host",
              "edge-and-uptime", "frontend-health")

service_health = Dashboard(
    "service-health", "Service health", "10-platform", runbook="docs/runbooks/api-health.md", annotations=True,
    description="The daily check: is the API up, fast and error-free? Tiles use the same thresholds as the alerts.",
    panels=[
        stat("Targets down", "count(up == 0) or vector(0)", "short", "zero_ok", "Scrape targets that are not answering (alert TargetDown)."),
        stat("Requests/s (api)", 'sum(coresync:http_requests:rate5m{service="api"}) or vector(0)', "reqps", None, "API request rate, last 5 minutes."),
        stat("5xx ratio (api)", 'coresync:http_errors:ratio_rate5m{service="api"} or vector(0)', "percentunit", "err_ratio",
             "Share of API requests answered 5xx; amber 1 %, red 5 % (alert ServerErrors).", decimals=2),
        stat("p95 latency (api)", 'coresync:http_request_duration_seconds:p95_5m{service="api"} or vector(0)', "s", "latency",
             "95th percentile request duration; the latency SLO is 300 ms."),
        stat("Worker saturation", 'sum(coresync_http_requests_in_flight{service="api"}) / max(coresync_gunicorn_workers{service="api"}) or vector(0)',
             "percentunit", "saturation", "In-flight requests over gunicorn threads; alert ApiSaturation at 80 %."),
        stat("Availability (30 d)", '1 - coresync:http_errors:ratio_avg30d', "percentunit", "slo",
             "Non-5xx share over 30 days against the 99.5 % beta SLO (shows no data until a day of history exists).", decimals=3),
        ts("Request rate by service", [("sum by (service) (rate(coresync_http_request_total[$__rate_interval]))", "{{service}}")], "reqps"),
        ts("Errors by status", [('sum by (status) (rate(coresync_http_request_total{service="api",status=~"[45].."}[$__rate_interval]))', "{{status}}")],
           "reqps", "4xx and 5xx responses of the API by status code.", stack=True),
        ts("API latency", [('histogram_quantile(0.5, sum by (le) (rate(coresync_http_request_duration_seconds_bucket{service="api"}[$__rate_interval])))', "p50"),
                           ("coresync:http_request_duration_seconds:p95_5m{service=\"api\"}", "p95"),
                           ("coresync:http_request_duration_seconds:p99_5m{service=\"api\"}", "p99")], "s",
           "Request duration percentiles; the line is the 300 ms SLO.", line="latency"),
        ts("Events service latency p95", [('coresync:http_request_duration_seconds:p95_5m{service="events"}', "p95")], "s", "p95 of the SSE service's HTTP requests."),
        ts("Saturation and worker aborts", [('sum(coresync_http_requests_in_flight{service="api"}) / max(coresync_gunicorn_workers{service="api"})', "saturation"),
                                            ('sum(increase(coresync_gunicorn_worker_aborts_total[$__rate_interval]))', "worker aborts")], "short",
           "Saturation (1 = every thread busy, line at the 0.8 alert) and gunicorn workers killed after a timeout.", line="saturation"),
        ts("Unhandled exceptions by class", [("sum by (exception) (increase(coresync_http_exceptions_total[$__rate_interval]))", "{{exception}}")], "short",
           "Exceptions turned into a 500, by exception class.", stack=True, bars=True),
    ])

api_endpoints = Dashboard(
    "api-endpoints", "API endpoints", "10-platform", runbook="docs/runbooks/api-health.md", tags=("drilldown",), annotations=True,
    variables=(("url_rule", 'label_values(coresync_http_request_duration_seconds_count{service="api"}, url_rule)'),),
    description="Drill-down per route (Flask url rule). Pick routes with the variable.",
    panels=[
        stat("Rate (selected)", f'sum(rate({API_REQ[:-1]},url_rule=~"$url_rule"}}[$__rate_interval])) or vector(0)', "reqps", None, "Requests per second for the selected routes."),
        stat("5xx ratio (selected)", f'sum(rate({API_REQ[:-1]},url_rule=~"$url_rule",status_class="5xx"}}[$__rate_interval])) / sum(rate({API_REQ[:-1]},url_rule=~"$url_rule"}}[$__rate_interval])) or vector(0)',
             "percentunit", "err_ratio", "Share of 5xx for the selected routes.", decimals=2),
        stat("p95 (selected)", 'max(coresync:http_route_duration_seconds:p95_5m{service="api",url_rule=~"$url_rule"}) or vector(0)', "s", "latency",
             "Slowest p95 among the selected routes."),
        ts("Rate by route", [(f'sum by (url_rule) (rate({API_REQ[:-1]},url_rule=~"$url_rule"}}[$__rate_interval]))', "{{url_rule}}")], "reqps", "Requests per second per selected route."),
        ts("p95 by route", [('coresync:http_route_duration_seconds:p95_5m{service="api",url_rule=~"$url_rule"}', "{{url_rule}}")], "s",
           "95th percentile per selected route; the line is the 300 ms SLO.", line="latency"),
        ts("5xx by route", [(f'sum by (url_rule) (rate({API_REQ[:-1]},url_rule=~"$url_rule",status_class="5xx"}}[$__rate_interval]))', "{{url_rule}}")], "reqps",
           "5xx responses per second per selected route."),
        table("Top 10 routes by rate", f'topk(10, sum by (url_rule) (rate({API_REQ[:-1]}}}[5m])))', "reqps", "Busiest routes right now.",
              {"Value": "req/s", "url_rule": "route"}, sort="Value"),
        table("Slowest 5 routes (p95)", 'topk(5, coresync:http_route_duration_seconds:p95_5m{service="api"})', "s", "Routes with the highest p95, last 5 minutes.",
              {"Value": "p95", "url_rule": "route"}, sort="Value"),
        table("Top 10 routes by errors", f'topk(10, sum by (url_rule) (rate({API_REQ[:-1]},status_class="5xx"}}[15m]))) > 0', "reqps", "Routes with the most 5xx in 15 minutes.",
              {"Value": "5xx/s", "url_rule": "route"}, sort="Value"),
    ])

background_jobs = Dashboard(
    "background-jobs", "Background jobs", "10-platform", runbook="docs/runbooks/job-backlog.md", annotations=True,
    variables=(("queue", "label_values(coresync_jobs_queue_depth, queue)"),),
    description="Dramatiq queues, failures and the freshness of the periodic jobs.",
    panels=[
        stat("Worker heartbeat age", "time() - max(coresync_worker_heartbeat_timestamp_seconds) or vector(0)", "s", [(None, "green"), (600, "orange"), (900, "red")],
             "Seconds since the last worker heartbeat job (alert WorkerHeartbeatMissing at 15 minutes)."),
        stat("Queue depth (ready)", 'sum(coresync_jobs_queue_depth{state="ready",queue=~"$queue"}) or vector(0)', "short", [(None, "green"), (100, "orange"), (500, "red")],
             "Jobs waiting to run (alert JobQueueBacklog at 500)."),
        stat("Dead letters", 'sum(coresync_jobs_queue_depth{state="dead"}) or vector(0)', "short", "any_warn", "Jobs that exhausted their retries and sit in the dead-letter queue."),
        stat("Failures (1 h)", "sum(increase(dramatiq_message_errors_total[1h])) or vector(0)", "short", [(None, "green"), (1, "orange"), (10, "red")], "Failed job runs in the last hour."),
        stat("Periodic jobs overdue", 'count(ALERTS{alertname="JobOverdue",alertstate="firing"}) or vector(0)', "short", "any_warn",
             "Periodic jobs that missed three runs (alert JobOverdue)."),
        stat("In progress", "sum(dramatiq_messages_inprogress) or vector(0)", "short", None, "Jobs being processed right now."),
        ts("Jobs per second by actor", [("sum by (actor_name) (rate(dramatiq_messages_total[$__rate_interval]))", "{{actor_name}}")], "ops", "Processed jobs per second.", stack=True),
        ts("Failures and retries by actor", [("sum by (actor_name) (increase(dramatiq_message_errors_total[$__rate_interval]))", "{{actor_name}} errors"),
                                             ("sum by (actor_name) (increase(dramatiq_message_retries_total[$__rate_interval]))", "{{actor_name}} retries")], "short"),
        ts("p95 duration by actor", [("histogram_quantile(0.95, sum by (actor_name, le) (rate(dramatiq_message_duration_milliseconds_bucket[$__rate_interval])))", "{{actor_name}}")],
           "ms", "95th percentile job duration."),
        ts("Queue depth by queue", [('max by (queue, state) (coresync_jobs_queue_depth{queue=~"$queue"})', "{{queue}} {{state}}")], "short", "Ready, delayed and dead messages per queue; the line is the 500 alert."),
        ts("Scheduler", [("sum(increase(coresync_scheduler_enqueue_failures_total[$__rate_interval]))", "enqueue failures"),
                         ("time() - max(coresync_scheduler_last_tick_timestamp_seconds)", "seconds since last tick")], "short",
           "Periodic ticks that could not be enqueued, and the age of the last tick (alert SchedulerStopped at 180 s)."),
        table("Last success of periodic jobs", "sort_desc(coresync:job_last_success_age_seconds)", "s",
              "Seconds since each periodic job last succeeded; compare with the expected interval in docs/observability/metrics.md.",
              {"Value": "age", "exported_job": "job"}, sort="Value"),
    ])

sse = Dashboard(
    "live-notifications", "Live notifications (SSE)", "10-platform", runbook="docs/runbooks/api-health.md", annotations=True,
    description="Server-sent events: connections, delivery latency, rejections.",
    panels=[
        stat("Open streams", "sum(coresync_sse_open_streams) or vector(0)", "short", None, "SSE streams open across all events processes."),
        stat("p95 delivery latency", "histogram_quantile(0.95, sum by (le) (rate(coresync_sse_delivery_latency_seconds_bucket[5m]))) or vector(0)", "s",
             [(None, "green"), (0.5, "orange"), (1, "red")], "Publish to frame written (alert SseDeliveryLatencyHigh at 1 s)."),
        stat("Rejected/s", 'sum(rate(coresync_sse_connections_total{outcome="rejected"}[5m])) or vector(0)', "ops", "any_warn", "Connections refused by a limit (alert SseConnectionsRejected).", decimals=2),
        stat("Reconnects/s", "sum(rate(coresync_sse_reconnects_total[5m])) or vector(0)", "ops", None, "Streams resumed with Last-Event-ID.", decimals=2),
        ts("Delivery latency", [("histogram_quantile(0.5, sum by (le) (rate(coresync_sse_delivery_latency_seconds_bucket[$__rate_interval])))", "p50"),
                                ("histogram_quantile(0.95, sum by (le) (rate(coresync_sse_delivery_latency_seconds_bucket[$__rate_interval])))", "p95"),
                                ("histogram_quantile(0.99, sum by (le) (rate(coresync_sse_delivery_latency_seconds_bucket[$__rate_interval])))", "p99")], "s",
           "The line is the 1 s alert threshold.", line=[(None, "green"), (1, "red")]),
        ts("Open streams per instance", [("coresync_sse_open_streams", "{{instance}}")], "short"),
        ts("Connections by outcome", [("sum by (outcome) (rate(coresync_sse_connections_total[$__rate_interval]))", "{{outcome}}")], "ops"),
        ts("Frames sent by event", [("sum by (event) (rate(coresync_sse_events_sent_total[$__rate_interval]))", "{{event}}")], "ops", stack=True),
        ts("Streams closed by reason", [("sum by (reason) (rate(coresync_sse_streams_closed_total[$__rate_interval]))", "{{reason}}")], "ops", stack=True),
    ])

data_stores = Dashboard(
    "data-stores", "Data stores", "10-platform", runbook="docs/runbooks/mongo.md", annotations=True,
    description="MongoDB and Redis, from the exporters and from the app's own view.",
    panels=[
        stat("Mongo", "min(mongodb_up) or vector(0)", "short", "up", "MongoDB answers the exporter (alert MongoDown).", mappings={"1": "UP", "0": "DOWN"}),
        stat("Replication lag", "max(mongodb_mongod_replset_member_replication_lag) or vector(0)", "s", [(None, "green"), (5, "orange"), (10, "red")],
             "Seconds a secondary lags (0 on a standalone)."),
        stat("Pool wait p95", "histogram_quantile(0.95, sum by (le) (rate(coresync_mongo_pool_checkout_wait_seconds_bucket[5m]))) or vector(0)", "s",
             [(None, "green"), (0.05, "orange"), (0.1, "red")], "Time the app waits for a Mongo connection (alert MongoPoolWaitHigh at 100 ms)."),
        stat("Redis memory", "redis_memory_used_bytes / (redis_memory_max_bytes > 0) or vector(0)", "percentunit", "ratio_high_bad",
             "Used over maxmemory (alert RedisMemoryHigh at 80 %).", decimals=1),
        stat("Redis evictions (1 h)", "sum(increase(redis_evicted_keys_total[1h])) or vector(0)", "short", "any_warn", "Keys evicted; should be zero with noeviction."),
        stat("App Redis errors (1 h)", "sum(increase(coresync_redis_errors_total[1h])) or vector(0)", "short", [(None, "green"), (1, "orange"), (50, "red")],
             "Redis calls that failed inside the app."),
        ts("Mongo command p95 by command", [("histogram_quantile(0.95, sum by (command, le) (rate(coresync_mongo_command_duration_seconds_bucket[$__rate_interval])))", "{{command}}")], "s",
           "Command duration as seen by the app."),
        ts("Slow commands by collection", [("sum by (collection) (rate(coresync_mongo_slow_commands_total[$__rate_interval]))", "{{collection}}")], "ops",
           "Commands slower than 100 ms.", stack=True),
        ts("Connection pool", [("sum(coresync_mongo_pool_checked_out)", "checked out"), ("sum(increase(coresync_mongo_pool_checkout_failures_total[$__rate_interval]))", "checkout failures"),
                               ("sum(increase(coresync_mongo_command_errors_total[$__rate_interval]))", "command errors")], "short"),
        ts("Mongo operations", [("sum by (legacy_op_type) (rate(mongodb_ss_opcounters[$__rate_interval]))", "{{legacy_op_type}}")], "ops", "Server operation counters from the exporter."),
        ts("Redis memory", [("redis_memory_used_bytes", "used"), ("redis_memory_max_bytes", "maxmemory")], "bytes"),
        ts("Redis errors in the app by component", [("sum by (component) (increase(coresync_redis_errors_total[$__rate_interval]))", "{{component}}")], "short", stack=True, bars=True),
    ])

host = Dashboard(
    "containers-and-host", "Containers and host", "10-platform", runbook="docs/runbooks/edge-host.md", annotations=True,
    description="CPU, memory, restarts, disk, clock and backups.",
    panels=[
        stat("Containers restarting", 'count(changes(container_start_time_seconds{name!=""}[30m]) >= 3) or vector(0)', "short", "zero_ok", "Containers that restarted 3+ times in 30 minutes."),
        stat("OOM kills (24 h)", 'sum(increase(container_oom_events_total{name!=""}[24h])) or vector(0)', "short", "zero_ok", "Containers killed for running out of memory."),
        stat("Host CPU", '1 - avg(rate(node_cpu_seconds_total{mode="idle"}[5m])) or vector(0)', "percentunit", "ratio_high_bad", "Busy share of all CPUs."),
        stat("Disk free (min)", 'min(node_filesystem_avail_bytes{fstype!~"tmpfs|overlay|squashfs"} / node_filesystem_size_bytes{fstype!~"tmpfs|overlay|squashfs"})', "percentunit",
             [(None, "red"), (0.1, "orange"), (0.2, "green")], "Least free share over the host filesystems.", decimals=1),
        stat("Clock offset", "abs(max(node_timex_offset_seconds)) or vector(0)", "s", [(None, "green"), (0.1, "orange"), (0.5, "red")], "Offset from NTP; TOTP and JWT break above 0.5 s."),
        stat("Backup age", "time() - max(coresync_backup_last_success_timestamp_seconds)", "s", [(None, "green"), (86400, "orange"), (93600, "red")],
             "Seconds since the last successful backup (alert BackupStale at 26 h; no data until a backup ran)."),
        ts("CPU by container", [('sum by (name) (rate(container_cpu_usage_seconds_total{name!=""}[$__rate_interval]))', "{{name}}")], "short", "CPU cores used per container."),
        ts("Memory by container", [('sum by (name) (container_memory_working_set_bytes{name!=""})', "{{name}}")], "bytes", "Working set per container."),
        ts("Restarts and OOM", [('sum by (name) (changes(container_start_time_seconds{name!=""}[$__rate_interval]))', "{{name}} restarts"),
                                ('sum by (name) (increase(container_oom_events_total{name!=""}[$__rate_interval]))', "{{name}} OOM")], "short", bars=True),
        ts("Disk used and inodes", [('1 - node_filesystem_avail_bytes{fstype!~"tmpfs|overlay|squashfs"} / node_filesystem_size_bytes{fstype!~"tmpfs|overlay|squashfs"}', "{{mountpoint}} space"),
                                    ('1 - node_filesystem_files_free{fstype!~"tmpfs|overlay|squashfs"} / node_filesystem_files{fstype!~"tmpfs|overlay|squashfs"}', "{{mountpoint}} inodes")],
           "percentunit", "Used share; inodes alert at 90 %.", line="ratio_high_bad", maximum=1),
        ts("Network and pressure", [("sum(rate(node_network_receive_bytes_total[$__rate_interval]))", "receive"), ("sum(rate(node_network_transmit_bytes_total[$__rate_interval]))", "transmit")], "Bps"),
        ts("Backup size", [("coresync_backup_size_bytes", "last backup")], "bytes", "Size of the last backup archive."),
    ])

edge = Dashboard(
    "edge-and-uptime", "Edge and uptime", "10-platform", runbook="docs/runbooks/edge-host.md", annotations=True,
    description="Blackbox probes of the public endpoints and the TLS certificate.",
    panels=[
        stat("Probes failing", "count(probe_success == 0) or vector(0)", "short", "zero_ok", "Probe targets that fail (alert ProbeFailing)."),
        stat("TLS days left (min)", "min((probe_ssl_earliest_cert_expiry - time()) / 86400)", "d", "days_left", "Days until the first certificate expires (alert at 14).", decimals=0),
        stat("Ready probe latency", 'max(probe_duration_seconds{target="api_ready"}) or vector(0)', "s", "latency", "Duration of the /health/ready probe."),
        ts("Probe success by target", [("probe_success", "{{target}}")], "short", "1 = up, 0 = down.", maximum=1),
        ts("Probe duration by target", [("probe_duration_seconds", "{{target}}")], "s"),
        ts("TLS expiry per host", [("(probe_ssl_earliest_cert_expiry - time()) / 86400", "{{target}}")], "d", "Days left; the line is the 14-day alert.", line="days_left"),
        text("Proxy request rate", "Not enabled: nginx proxy metrics are a separate item (OI-007). Until then request rates come from the API (Service health).", w=12, h=8),
    ])

VITALS_P75 = 'histogram_quantile(0.75, sum by ({by}le) (rate(coresync_web_vitals_{name}_bucket{sel}[1h])))'


LCP_STEPS = [(None, "green"), (2.5, "orange"), (4, "red")]      # Core Web Vitals thresholds


def vitals_p75(name, sel="", by=""):
    """p75 over 1 h: beacons are sampled and consent-only (OB-22), so a short window would be mostly empty."""
    return VITALS_P75.format(name=name, sel=sel, by=by)


frontend = Dashboard(
    "frontend-health", "Frontend health", "10-platform", runbook="docs/runbooks/api-health.md", annotations=True,
    description="Browser error reports, CSP violations and real-user web vitals (sampled, only from visitors who allowed analytics).",
    panels=[
        stat("Error reports (1 h)", "sum(increase(coresync_frontend_errors_total[1h])) or vector(0)", "short", [(None, "green"), (20, "orange"), (100, "red")], "Accepted browser and server error reports."),
        stat("CSP reports (1 h)", "sum(increase(coresync_csp_reports_total[1h])) or vector(0)", "short", [(None, "green"), (10, "orange"), (100, "red")], "Content-Security-Policy violation reports."),
        stat("Dropped reports (1 h)", "sum(increase(coresync_frontend_errors_dropped_total[1h])) or vector(0)", "short", "any_warn", "Reports refused: rate limited, oversize or invalid."),
        stat("LCP p75 (1 h)", vitals_p75("seconds", '{metric="LCP"}'), "s", LCP_STEPS,
             "Largest contentful paint, 75th percentile of sampled page views; Core Web Vitals: good under 2.5 s, poor over 4 s. No data = no beacons."),
        stat("INP p75 (1 h)", vitals_p75("seconds", '{metric="INP"}'), "s", [(None, "green"), (0.2, "orange"), (0.5, "red")],
             "Interaction to next paint, 75th percentile; good under 200 ms, poor over 500 ms."),
        stat("CLS p75 (1 h)", vitals_p75("cls"), "none", [(None, "green"), (0.1, "orange"), (0.25, "red")],
             "Cumulative layout shift (unitless), 75th percentile; good under 0.1, poor over 0.25.", decimals=2),
        ts("Errors by source", [("sum by (source) (increase(coresync_frontend_errors_total[$__rate_interval]))", "{{source}}")], "short", stack=True, bars=True),
        ts("Dropped reports and beacons by reason", [("sum by (reason) (increase(coresync_frontend_errors_dropped_total[$__rate_interval]))", "errors: {{reason}}"),
                                                     ("sum by (reason) (increase(coresync_web_vitals_rejected_total[$__rate_interval]))", "vitals: {{reason}}")],
           "short", "Error reports and web-vitals beacons the API refused (schema, size, rate limited).", stack=True, bars=True),
        ts("CSP reports by directive", [("sum by (directive) (increase(coresync_csp_reports_total[$__rate_interval]))", "{{directive}}")], "short", stack=True, bars=True),
        ts("LCP p75 by route group", [(vitals_p75("seconds", '{metric="LCP"}', "route_group, "), "{{route_group}}")], "s",
           "Per SPA section, 1 h window; lines at the 2.5 s 'good' and 4 s 'poor' thresholds.", line=LCP_STEPS),
        ts("INP and TTFB p75 by route group", [(vitals_p75("seconds", '{metric="INP"}', "route_group, "), "INP {{route_group}}"),
                                               (vitals_p75("seconds", '{metric="TTFB"}', "route_group, "), "TTFB {{route_group}}")], "s",
           "Responsiveness (INP, good under 200 ms) and server response as the browser saw it (TTFB, good under 800 ms)."),
        ts("CLS p75 by route group", [(vitals_p75("cls", "", "route_group, "), "{{route_group}}")], "none",
           "Layout shift per SPA section; good under 0.1."),
    ])

DASHBOARDS = [service_health, api_endpoints, background_jobs, sse, data_stores, host, edge, frontend]
