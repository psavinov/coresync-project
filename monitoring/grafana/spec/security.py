"""30 Security (security role): aggregate counters only, never an IP or an account (OB-17)."""
from build_dashboards import Dashboard, stat, table, text, ts

auth = Dashboard(
    "auth-and-abuse", "Auth and abuse", "30-security", runbook="docs/runbooks/security-incident.md", annotations=True,
    description="Sign-in health and abuse signals. Aggregate counters only: no IPs, no accounts.",
    panels=[
        stat("Failed logins/min", 'sum(rate(coresync_security_events_total{event="login_failed"}[5m])) * 60 or vector(0)', "short", [(None, "green"), (10, "orange"), (30, "red")],
             "Failed password sign-ins per minute (alert LoginFailureBurst at 30).", decimals=1),
        stat("Throttles (10 min)", 'sum(increase(coresync_security_events_total{event=~"login_throttled|mfa_throttled"}[10m])) or vector(0)', "short", [(None, "green"), (1, "orange"), (5, "red")],
             "Accounts throttled after repeated failures."),
        stat("Rate-limited/min", 'sum(rate(coresync_rate_limit_hits_total[5m])) * 60 or vector(0)', "short", [(None, "green"), (20, "orange"), (60, "red")], "Requests refused by a rate limiter.", decimals=1),
        stat("Limiter fail-open (1 h)", "sum(increase(coresync_rate_limiter_fail_open_total[1h])) or vector(0)", "short", "zero_ok", "Calls allowed because Redis was unreachable: limits are OFF."),
        stat("Refresh-token reuse (24 h)", 'sum(increase(coresync_security_events_total{event="refresh_token_reused"}[24h])) or vector(0)', "short", "any_warn", "A stolen refresh token replayed."),
        stat("Authz denials/min", 'sum(rate(coresync_security_events_total{event="authz_denied"}[5m])) * 60 or vector(0)', "short", [(None, "green"), (20, "orange"), (60, "red")],
             "Requests refused for lack of permission.", decimals=1),
        ts("Sign-in attempts by method and outcome", [("sum by (method, outcome) (increase(coresync_auth_attempts_total[$__rate_interval]))", "{{method}} {{outcome}}")], "short", stack=True, bars=True),
        ts("Security events", [("sum by (event) (increase(coresync_security_events_total[$__rate_interval]))", "{{event}}")], "short", "Every security event by name.", stack=True, bars=True),
        ts("Rate-limit hits by limiter", [("sum by (limiter) (increase(coresync_rate_limit_hits_total[$__rate_interval]))", "{{limiter}}")], "short", stack=True, bars=True),
        ts("Limiter fail-open", [("sum by (op) (increase(coresync_rate_limiter_fail_open_total[$__rate_interval]))", "{{op}}")], "short", "Any value means limits were not enforced.", bars=True),
        ts("401 and 403 share", [('sum(rate(coresync_http_request_total{status=~"401|403"}[$__rate_interval])) / sum(rate(coresync_http_request_total[$__rate_interval]))', "401/403 of all requests")],
           "percentunit", "The alert UnauthorizedSurge fires at 40 %.", line=[(None, "green"), (0.4, "red")]),
        ts("Passkey and password share", [('sum by (method) (increase(coresync_auth_attempts_total{outcome="success"}[$__rate_interval]))', "{{method}}")], "short", "Successful sign-ins by method.", stack=True),
    ])

staff = Dashboard(
    "staff-and-admin-activity", "Staff and admin activity", "30-security", runbook="docs/runbooks/security-incident.md", annotations=True,
    description="Admin API denials, role changes, moderation and privacy requests.",
    panels=[
        stat("Admin denials (1 h)", 'sum(increase(coresync_security_events_total{event="admin_denied"}[1h])) or vector(0)', "short", [(None, "green"), (1, "orange"), (3, "red")], "Denied staff requests (alert StaffAccessDenied at 3)."),
        stat("Role grants (24 h)", 'sum(increase(coresync_security_events_total{event="staff_role_granted"}[24h])) or vector(0)', "short", "any_warn", "Staff roles granted; each one deserves a look."),
        stat("Staff sessions ended (24 h)", 'sum(increase(coresync_security_events_total{event="staff_sessions_ended"}[24h])) or vector(0)', "short", None, "Staff sessions ended by an administrator."),
        stat("Open abuse reports", "coresync_moderation_reports_open", "short", [(None, "green"), (10, "orange"), (20, "red")], "Reports waiting for moderation."),
        stat("Failed privacy requests (24 h)", 'sum(increase(coresync_privacy_requests_total{outcome="failed"}[24h])) or vector(0)', "short", "any_warn", "Export or erasure requests that failed."),
        ts("Admin denials over time", [('sum(increase(coresync_security_events_total{event="admin_denied"}[$__rate_interval]))', "admin_denied")], "short", bars=True),
        ts("Role grants and session ends", [('sum by (event) (increase(coresync_security_events_total{event=~"staff_.*"}[$__rate_interval]))', "{{event}}")], "short", "Staff role grants and ended staff sessions.", bars=True, stack=True),
        ts("Moderation queue", [("coresync_moderation_reports_open", "open reports"), ("coresync_moderation_oldest_open_age_seconds / 3600", "oldest age (h)")], "short",
           "Open reports and the age of the oldest in hours; alert at 20 reports or 48 h."),
        ts("Privacy requests", [("sum by (kind, outcome) (increase(coresync_privacy_requests_total[$__rate_interval]))", "{{kind}} {{outcome}}")], "short", "Data export and erasure requests by outcome.", stack=True, bars=True),
    ])

DASHBOARDS = [auth, staff]
