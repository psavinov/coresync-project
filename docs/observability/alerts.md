# Alert catalog (OB-14)

Rules: `monitoring/alerts.yml` (alerts), `monitoring/rules.yml` (recording rules); tests: `monitoring/alerts.test.yml` and `alerts.long.test.yml` (every alert has a firing case; run `make alert-rules-test`). Every alert has `summary` and `runbook` annotations. Routing: `monitoring/alertmanager.yml` — **critical** mail at once (repeat 1 h, optional Telegram receiver), **warning** mail, **info** one daily digest, no quiet hours (single operator; revisit with a second operator). `Watchdog` always fires and is the input of the external dead-man check (OI-005).

The app's `job` label (periodic job name) is exported as `exported_job` because it clashes with the Prometheus scrape label.

| Alert | Condition | Severity | Runbook |
|---|---|---|---|
| ApiSaturation | in-flight / gunicorn threads > 0.8 for 10 m | warning | api-health |
| GunicornWorkerTimeouts | any worker abort in 15 m | warning | api-health |
| RateLimiterFailOpen | any fail-open in 5 m (limits off) | critical | redis |
| UnhandledExceptions | > 10 of one class in 10 m | warning | api-health |
| RefreshTokenReuse / …Burst | any / > 5 in 15 m | warning / critical | security-incident |
| SseDeliveryLatencyHigh | p95 > 1 s for 10 m | warning | api-health |
| SseConnectionsRejected | any rejection in 10 m | warning | api-health |
| JobQueueBacklog | ready > 500 for 10 m | warning | job-backlog |
| JobDeadLetters | dead-letter depth grew in 15 m | warning | job-backlog |
| JobOverdue | no success for three runs (daily jobs: 27 h) | warning | job-backlog |
| WorkerHeartbeatMissing / SchedulerStopped | > 15 m / > 3 m | critical | job-backlog |
| SchedulerEnqueueFailures | any in 10 m | warning | job-backlog |
| MongoDown / RedisDown | exporter reports down 2 m | critical | mongo / redis |
| MongoReplicationLag | > 10 s for 5 m (replica set only) | warning | mongo |
| MongoSlowCommandsHigh | > 1/s over 100 ms for 10 m | warning | index-failure |
| MongoPoolWaitHigh | p95 wait > 100 ms for 10 m | warning | mongo |
| RedisMemoryHigh / RedisEvictions / RedisClientErrors | > 80 % maxmemory / any eviction / > 5 errors in 5 m | warning | redis |
| EmailHardBounceRatio | > 5 % of ≥ 20 mails in 1 h | critical | mass-bounce |
| EmailComplaintRatio | > 0.3 % of ≥ 100 mails in 24 h | warning | mass-bounce |
| EmailOutboxStuck / InboundMailStale | oldest unsent > 30 m / mailbox unread 30 m | warning | job-backlog / mass-bounce |
| WebhookFailureRatio / PushFailureRatio | > 50 % / > 30 % of ≥ 10 in 30 m | warning | job-backlog |
| StorageErrors | > 5 errors in 10 m | warning | job-backlog |
| AiFallbackRatioHigh / AiProviderSlow | > 50 % of ≥ 10 in 1 h / p95 > 8 s | warning | ai-cost |
| AiCostBudgetBurn | > USD 10 in 24 h (placeholder cap, BR-13) | warning | ai-cost |
| ProbeFailing | probe down 5 m | critical | edge-host |
| TlsCertExpiringSoon | < 14 days | warning | tls-cert |
| DiskFillingUp / InodesLow | full within 4 days / < 10 % inodes | warning | edge-host |
| DiskSpaceLow / DiskSpaceCritical | < 15 % free 10 m / < 5 % free 5 m (inhibits the other two disk alerts) | warning / critical | edge-host |
| ContainerRestarting / ContainerOomKilled | ≥ 3 starts in 30 m / any OOM | warning / critical | edge-host |
| HostMemoryHigh / ClockSkew | > 90 % / offset > 0.5 s or unsynced | warning | edge-host |
| BackupStale / RestoreDrillOverdue | > 26 h / > 35 days | critical / warning | backup-restore |
| PrivacyRequestFailed | any failed export or erasure in 1 h | warning | privacy-requests |
| SupportTicketUnanswered / ModerationBacklog | oldest > 3 days / reports > 2 days or > 20 | warning | support-tickets / moderation |
| NoSignUps24h / NoCheckIns6h | none in 24 h / 6 h (07–21 UTC) | info | none: a digest line; check the release and the sign-up flow by hand |
| KpiStale | `coresync_kpi_as_of` older than 51 h | warning | job-backlog |
| ExporterDown | business exporter down or failing 5 m | warning | mongo |
| Watchdog | always | none | — |
| AlertmanagerDown / …NotificationsFailing | down 2 m / any failed send in 15 m | critical / warning | prometheus-production |
| PrometheusRuleFailures / …NotificationsDropped / ScrapeFailing / PrometheusDiskLow | see rules | warning | prometheus-production |
| SeriesGrowth, ScrapeSampleLimit | OB-02 | warning | adding-a-metric |
| AvailabilityFastBurn / SlowBurn | 5xx ratio 14.4× / 6× the 0.5 % budget (1 h+5 m / 6 h+30 m) | critical / warning | api-health |
| LatencySloBreach | api p95 > 300 ms for 15 m | warning | api-health |

Deviations from the plan, on purpose: `KpiStale` uses 51 h, not 36 h, because the KPIs describe the last complete day and are aggregated at 01:10, so they are 25–49 h old by design. `ErasureRequestNearSla` and `ExportRequestStuck` became `PrivacyRequestFailed`: both requests are synchronous (OI-011), so there is no pending age. `RefreshTokenReuse` is a warning for one event and `RefreshTokenReuseBurst` is critical.

Recording rules (`rules.yml`): `coresync:http_errors:ratio_rate{5m,30m,1h,6h}` and `ratio_avg30d`, `coresync:http_requests:rate5m`, `coresync:http_request_duration_seconds:p95_5m|p99_5m`, `coresync:http_route_duration_seconds:p95_5m`, `coresync:job_last_success_age_seconds`.
