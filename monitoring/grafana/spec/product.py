"""40 Product (business; aggregate only; default range 30 d, refresh 5 m) (OB-18, OB-13 for Revenue).

Every number is an aggregate from the business exporter or a domain counter (docs/privacy/business-metrics.md): a
bucket of fewer than 5 users is absent, so a missing tile means "too few to show", not zero. Each KPI dashboard has a
"Data as of" tile with the day the KPIs describe.
"""
from build_dashboards import Dashboard, stat, table, text, ts

KPI = 'coresync_kpi{kpi="%s"}'
AS_OF = stat("Data as of", "coresync_kpi_as_of_timestamp_seconds * 1000", "dateTimeAsIso", None,
             "The UTC day the daily KPIs describe (the last complete day). Nothing here is live.")
NO_DATA_NOTE = "A tile without a value means fewer than 5 users contribute (privacy floor), not zero."
EXTERNAL_TABLES = ("Retention and cohort tables stay in `/admin/kpis` and Metabase: a cohort-date label would grow without bound, "
                   "so Prometheus only holds the pooled rates. " + NO_DATA_NOTE)


def kpi(name):
    return KPI % name


growth = Dashboard(
    "growth-and-activation", "Growth and activation", "40-product", description="Are people signing up and getting to a working plan? " + NO_DATA_NOTE,
    panels=[
        stat("Sign-ups (last day)", kpi("signups"), "short", None, "Accounts created on the day shown in 'Data as of'."),
        stat("Sign-ups 7 d vs previous 7 d", f'avg_over_time({kpi("signups")}[7d]) / avg_over_time({kpi("signups")}[7d] offset 7d)', "percentunit",
             [(None, "orange"), (1, "green")], "Average daily sign-ups of the last 7 days over the 7 days before (1 = unchanged).", decimals=0),
        stat("Activation rate", kpi("activation_rate"), "percentunit", [(None, "orange"), (0.4, "green")],
             "Share of new users who did a first check-in within 24 h, pooled over 7 cohort days; beta target 40 %.", decimals=0),
        stat("Verified share", 'coresync_entities{kind="users",state="verified"} / coresync_entities{kind="users",state="total"}', "percentunit", None,
             "Users with a verified e-mail over all users (hourly).", decimals=0),
        AS_OF,
        ts("Sign-ups per day", [(kpi("signups"), "sign-ups")], "short", "One value per day.", bars=True),
        ts("Funnel (7-day completion)", [('coresync_kpi{kpi=~"funnel_.*_rate"}', "{{kpi}}")], "percentunit",
           "Share of a sign-up cohort that reached each step within 7 days, pooled over 7 cohort days.", maximum=1),
        ts("Activation trend", [(kpi("activation_rate"), "activation")], "percentunit", "The line is the 40 % beta target.", line=[(None, "orange"), (0.4, "green")], maximum=1),
        ts("Users by state", [("coresync_users_by_state", "{{state}}")], "short", "Buckets under 5 users are absent."),
        ts("Created per day (values, goals, actions)", [('sum by (event) (increase(coresync_domain_events_total{event=~"value_created|goal_created|action_created"}[1d]))', "{{event}}")],
           "short", "Domain counters, counted regardless of analytics consent.", stack=True, bars=True),
        ts("Users by language", [("coresync_users_by_language", "{{language}}")], "short", "Interface language; buckets under 5 are absent."),
        text("Reading this", "Cohort tables and retention by sign-up day live in `/admin/kpis` and Metabase (no cohort-date labels here).", w=12, h=8),
    ])

engagement = Dashboard(
    "engagement-and-retention", "Engagement and retention", "40-product", description="Do people come back and follow through? " + NO_DATA_NOTE,
    panels=[
        stat("DAU", kpi("dau"), "short", None, "Daily active users of the last complete day."),
        stat("WAU", kpi("wau"), "short", None, "Active users in the last 7 days."),
        stat("MAU", kpi("mau"), "short", None, "Active users in the last 30 days."),
        stat("Stickiness (DAU/MAU)", kpi("stickiness_ratio"), "percentunit", None, "Share of monthly users active on a given day.", decimals=0),
        stat("North star users", kpi("north_star_users_7d"), "short", None, "Users who followed through on their plan in the last 7 days."),
        AS_OF,
        ts("North star trend", [(kpi("north_star_users_7d"), "north star users")], "short"),
        ts("Check-ins per day", [('sum by (status) (increase(coresync_check_ins_total[1d]))', "{{status}}")], "short", "Done vs skipped check-ins, counted live.", stack=True, bars=True),
        ts("Follow-through rate (7 d)", [(kpi("follow_through_rate_7d"), "follow-through")], "percentunit", "The line is the 0.60 beta target.", line=[(None, "orange"), (0.6, "green")], maximum=1),
        ts("Retention D1 / D7 / D30", [('coresync_kpi{kpi=~"retention_d(1|7|30)"}', "{{kpi}}")], "percentunit", "Pooled over 7 cohort days.", maximum=1),
        ts("Check-ins per WAU", [(kpi("check_ins_per_wau"), "check-ins per active user")], "short"),
        text("Cohort tables", EXTERNAL_TABLES, w=12, h=8),
    ])

plan = Dashboard(
    "plan-quality", "Plan quality", "40-product",
    description="How complete and consistent are people's plans? Counts of whether fields are set, never their content. " + NO_DATA_NOTE,
    panels=[
        stat("Goals with all 3 targets", 'coresync_goals_by_targets_filled{filled="3"} / sum(coresync_goals_by_targets_filled)', "percentunit", [(None, "orange"), (0.5, "green")],
             "Open goals with min, mid and max set, over all open goals (the denominator).", decimals=0),
        stat("Open goals without actions", 'coresync_goal_issues{issue="without_actions"}', "short", None, "Open goals that have no action yet."),
        stat("Users with an active plan", 'coresync_users_by_structure{stage="active_plan"} / sum(coresync_users_by_structure)', "percentunit", [(None, "orange"), (0.5, "green")],
             "Users at stage 'active plan' over users with any stage; beta target 50 %.", decimals=0),
        stat("Alignment score (avg)", 'coresync_alignment_score{stat="avg"}', "short", None, "Report alignment score 0-100, average over users with a recent report."),
        stat("Stale goals", 'coresync_goal_issues{issue="stale"}', "short", None, "Open goals untouched for a long time."),
        stat("Plan data as of", "coresync_plan_stats_as_of_timestamp_seconds * 1000", "dateTimeAsIso", None, "When the hourly plan statistics were computed."),
        ts("Target fill by level", [("coresync_goal_target_fill_ratio", "{{level}}")], "percentunit", "Share of open goals with the min / mid / max target set.", maximum=1),
        ts("Goals by targets filled", [("coresync_goals_by_targets_filled", "{{filled}} of 3")], "short", "Stacked: open goals with 0, 1, 2 or 3 targets set.", stack=True, bars=True),
        ts("Plan stages", [("coresync_users_by_structure", "{{stage}}")], "short", "Users by how far their plan got: no values, values only, goals without actions, active plan.", stack=True),
        ts("Goal issues by type", [("coresync_goal_issues", "{{issue}}")], "short", "Open goals with a report issue."),
        ts("Alignment and follow-through", [("coresync_alignment_score", "alignment {{stat}}"), ("coresync_plan_follow_through_ratio * 100", "follow-through % {{stat}}")], "short",
           "Percentiles appear only when 5 or more users contribute."),
        ts("Value status shares", [("coresync_value_status", "{{status}}")], "percentunit", "Share of (user, value) pairs by report status.", stack=True, maximum=1),
    ])

social = Dashboard(
    "social-and-community", "Social and community", "40-product", description="Invites, connections and moderation load. " + NO_DATA_NOTE,
    panels=[
        stat("Pending invites", 'coresync_social_stock{state="invites_pending"}', "short", None, "Invites waiting for an answer (hourly)."),
        stat("Connections", 'coresync_social_stock{state="connections"}', "short", None, "Active connections (hourly)."),
        stat("Open reports", "coresync_moderation_reports_open", "short", [(None, "green"), (10, "orange"), (20, "red")], "Abuse reports waiting for moderation."),
        stat("Oldest open report", "coresync_moderation_oldest_open_age_seconds", "s", [(None, "green"), (86400, "orange"), (172800, "red")], "Alert ModerationBacklog at 2 days."),
        ts("Invites", [('sum by (action) (increase(coresync_social_actions_total{action=~"invite_.*"}[1d]))', "{{action}}")], "short", "Sent, accepted and declined per day.", bars=True, stack=True),
        ts("Messages and matches", [('sum by (action) (increase(coresync_social_actions_total{action=~"message_sent|match_computed"}[1d]))', "{{action}}")], "short", "Per day."),
        ts("Blocks, reports and filtered content", [('sum by (action) (increase(coresync_social_actions_total{action=~"user_blocked|report_filed|content_filtered"}[1d]))', "{{action}}")], "short",
           "Per day.", bars=True, stack=True),
        ts("Moderation backlog", [("coresync_moderation_reports_open", "open reports")], "short"),
        ts("Active conversations", [('coresync_social_stock{state="conversations_active"}', "with a message in 30 days")], "short"),
    ])

ai = Dashboard(
    "ai-coach", "AI coach", "40-product", description="Usage, quality and cost of the AI coach. Cost cap: placeholder USD 10 per day until BR-13. " + NO_DATA_NOTE,
    runbook="docs/runbooks/ai-cost.md",
    panels=[
        stat("Requests (24 h)", "sum(increase(coresync_ai_requests_total[24h])) or vector(0)", "short", None, "AI coach requests, all providers and outcomes."),
        stat("Fallback ratio (24 h)", 'sum(increase(coresync_ai_requests_total{outcome=~"fallback|timeout|invalid_output"}[24h])) / sum(increase(coresync_ai_requests_total{outcome!="cache_hit"}[24h])) or vector(0)',
             "percentunit", [(None, "green"), (0.2, "orange"), (0.5, "red")], "Requests that fell back, timed out or returned invalid output.", decimals=0),
        stat("Acceptance rate (7 d)", kpi("ai_acceptance_rate_7d"), "percentunit", [(None, "orange"), (0.3, "green")], "Suggestions accepted over shown; beta target 30 %.", decimals=0),
        stat("Helpful rate (7 d)", kpi("ai_helpful_rate_7d"), "percentunit", [(None, "orange"), (0.7, "green")], "Thumbs-up share; beta target 70 %.", decimals=0),
        stat("Cost (30 d)", "sum(increase(coresync_ai_cost_usd_total[30d])) or vector(0)", "currencyUSD", None, "Provider cost in US dollars."),
        AS_OF,
        ts("Requests by use case and outcome", [("sum by (use_case, outcome) (increase(coresync_ai_requests_total[$__rate_interval]))", "{{use_case}} {{outcome}}")], "short", stack=True, bars=True),
        ts("Provider latency p95", [('histogram_quantile(0.95, sum by (provider, le) (rate(coresync_ai_provider_duration_seconds_bucket{provider!="rules"}[$__rate_interval])))', "{{provider}}")], "s",
           "The line is the 8 s alert.", line=[(None, "green"), (8, "red")]),
        ts("Cache hit ratio", [('sum(increase(coresync_ai_requests_total{outcome="cache_hit"}[1d])) / sum(increase(coresync_ai_requests_total[1d]))', "cache hits")], "percentunit", "Share of AI requests answered from the cache, per day.", maximum=1),
        ts("Tokens", [("sum by (direction) (increase(coresync_ai_tokens_total[1d]))", "{{direction}}")], "short", "Per day.", stack=True, bars=True),
        ts("Cost per day vs cap", [("sum(increase(coresync_ai_cost_usd_total[1d]))", "cost")], "currencyUSD", "The line is the placeholder daily cap (alert AiCostBudgetBurn).", line=[(None, "green"), (10, "red")]),
        ts("Acceptance and helpful rate", [(kpi("ai_acceptance_rate_7d"), "acceptance"), (kpi("ai_helpful_rate_7d"), "helpful")], "percentunit", maximum=1),
    ])

support = Dashboard(
    "support-and-compliance", "Support and compliance", "40-product", runbook="docs/runbooks/support-tickets.md",
    description="Support queue and privacy requests. Export and erasure run inside the request, so only failures and counts exist (no pending age). " + NO_DATA_NOTE,
    panels=[
        stat("Open tickets", "sum(coresync_support_tickets_open)", "short", None, "Tickets waiting for staff, all types."),
        stat("Oldest ticket", "max(coresync_support_tickets_oldest_open_age_seconds)", "s", [(None, "green"), (86400, "orange"), (259200, "red")], "Alert SupportTicketUnanswered at 3 days."),
        stat("Failed privacy requests (30 d)", 'sum(increase(coresync_privacy_requests_total{outcome="failed"}[30d])) or vector(0)', "short", "any_warn", "Export or erasure requests that failed; handle by hand within 30 days."),
        stat("NPS", kpi("nps_score"), "short", [(None, "orange"), (30, "green")], "Net promoter score over 7 days of answers; shown from 5 answers; beta target 30 with 20 answers.", decimals=0),
        stat("CSAT", kpi("csat_mean"), "short", [(None, "orange"), (4, "green")], "Mean satisfaction (1-5); beta target 4.0.", decimals=1),
        AS_OF,
        ts("Open tickets by type", [("coresync_support_tickets_open", "{{type}}")], "short", stack=True),
        ts("Oldest open ticket by type", [("coresync_support_tickets_oldest_open_age_seconds / 86400", "{{type}}")], "d", "Age in days; alert at 3."),
        ts("Tickets opened per day", [('sum(increase(coresync_domain_events_total{event="support_ticket_opened"}[1d]))', "opened")], "short", bars=True),
        ts("Privacy requests", [("sum by (kind, outcome) (increase(coresync_privacy_requests_total[1d]))", "{{kind}} {{outcome}}")], "short", "Per day.", stack=True, bars=True),
        ts("NPS and CSAT", [(kpi("nps_score"), "NPS"), (kpi("csat_mean"), "CSAT")], "short"),
        ts("Data exports per day", [('sum(increase(coresync_domain_events_total{event="data_exported"}[1d]))', "exports")], "short", bars=True),
    ])

beta = Dashboard(
    "beta-exit-criteria", "Beta exit criteria", "40-product",
    description="One tile per BR-20 criterion (thresholds approved 2026-12-10, docs/privacy/business-metrics.md §9). Green = met, red = not yet. "
                "'No data' means too few users to show. Not metrics: no open Blocker/Must items, SR Critical/High closed. Privacy requests: see Support and compliance.",
    panels=[
        stat("Activation ≥ 40 %", kpi("activation_rate"), "percentunit", [(None, "red"), (0.4, "green")], "Pooled 7-day cohorts, four weeks in a row (check the Growth dashboard trend).", decimals=0),
        stat("D7 retention ≥ 25 %", kpi("retention_d7"), "percentunit", [(None, "red"), (0.25, "green")], "Pooled over 7 cohort days.", decimals=0),
        stat("D30 retention ≥ 15 %", kpi("retention_d30"), "percentunit", [(None, "red"), (0.15, "green")], "Pooled over 7 cohort days.", decimals=0),
        stat("North star ≥ 50 % of WAU", f'{kpi("north_star_users_7d")} / {kpi("wau")}', "percentunit", [(None, "red"), (0.5, "green")], "Users who followed through over weekly active users.", decimals=0),
        stat("Follow-through ≥ 0.60", kpi("follow_through_rate_7d"), "percentunit", [(None, "red"), (0.6, "green")], "Done over expected check-ins, 7 days.", decimals=0),
        stat("AI accepted ≥ 30 %", kpi("ai_acceptance_rate_7d"), "percentunit", [(None, "red"), (0.3, "green")], "Suggestions accepted over shown.", decimals=0),
        stat("AI helpful ≥ 70 %", kpi("ai_helpful_rate_7d"), "percentunit", [(None, "red"), (0.7, "green")], "Thumbs-up share.", decimals=0),
        stat("Active plan ≥ 50 % of users", 'coresync_users_by_structure{stage="active_plan"} / sum(coresync_users_by_structure)', "percentunit", [(None, "red"), (0.5, "green")], "Users at stage 'active plan'.", decimals=0),
        stat("NPS ≥ 30", kpi("nps_score"), "short", [(None, "red"), (30, "green")], "Needs 20 answers; the tile is empty below 5 and the answers count is in Support and compliance.", decimals=0),
        stat("CSAT ≥ 4.0", kpi("csat_mean"), "short", [(None, "red"), (4, "green")], "Mean satisfaction.", decimals=1),
        stat("Availability ≥ 99.5 % (28 d)", "1 - avg_over_time(coresync:http_errors:ratio_rate1h{service=\"api\"}[28d])", "percentunit", "slo", "Non-5xx share of API requests over 28 days.", decimals=2),
        AS_OF,
    ])

revenue = Dashboard(
    "revenue", "Revenue", "40-product", hidden=True,
    description="Placeholder until billing (plan 10, OB-13) exists: the panels are written, the series are absent, so the dashboard is kept out of Grafana (monitoring/grafana/hidden/). "
                "Churn = canceled in 30 d over active 30 d ago; trial to paid = converted over trial_started; ARPU = MRR over active subscriptions.",
    panels=[
        stat("MRR", "sum(coresync_mrr)", "short", None, "Monthly recurring revenue in minor currency units (cents)."),
        stat("Active subscriptions", 'sum(coresync_subscriptions{state="active"})', "short", None, "Subscriptions in state active."),
        stat("Trial to paid (30 d)", 'sum(increase(coresync_billing_events_total{event="converted"}[30d])) / sum(increase(coresync_billing_events_total{event="trial_started"}[30d]))', "percentunit", None,
             "Trials started in the window that converted."),
        stat("Churn (30 d)", 'sum(increase(coresync_billing_events_total{event="canceled"}[30d])) / sum(coresync_subscriptions{state="active"} offset 30d)', "percentunit", None,
             "Cancellations over the active base 30 days ago."),
        stat("Failed payments (30 d)", 'sum(increase(coresync_billing_events_total{event="payment_failed"}[30d]))', "short", None, "payment_failed events."),
        ts("Subscriptions by state", [("sum by (state) (coresync_subscriptions)", "{{state}}")], "short", stack=True),
        ts("Billing events", [("sum by (event) (increase(coresync_billing_events_total[1d]))", "{{event}}")], "short", "Per day.", stack=True, bars=True),
        ts("ARPU", [("sum(coresync_mrr) / sum(coresync_subscriptions{state=\"active\"})", "ARPU")], "short", "Minor units per active subscription."),
        text("Not built yet", "Available after plan 10 (billing).", w=12, h=8),
    ])

DASHBOARDS = [growth, engagement, plan, social, ai, support, beta, revenue]
