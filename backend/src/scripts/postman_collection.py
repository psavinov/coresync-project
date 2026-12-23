"""Write the Postman collection and environment: `python -m scripts.postman_collection [out_dir]` from backend/src.

Every operation of the OpenAPI spec (staff routes included) becomes one request with an example body, built like
`scripts.dump_openapi`: no database or network needed. The spec knows the routes, not good example values, so those are
in the tables below; a route with a request body but no example here is an error, and so is an example whose route is
gone. `make api-postman` writes the committed files in docs/api/postman/; test_postman_collection.py fails when they
are stale.
"""
import json
import os
import re
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parents[3] / "docs" / "api" / "postman"
SCHEMA = "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"
METHODS = ("get", "post", "put", "patch", "delete")
API = "/api/v1"

FOLDERS = {
    "App and health": ("health", "app_config", "rbac_me"),
    "Sign-up and login": ("auth", "auth_token", "mfa", "passkeys", "reauth", "verification", "password_reset", "email_change"),
    "Account": ("user", "account", "consents", "avatars", "storage", "unsubscribe"),
    "Values": ("value",),
    "Goals": ("goal",),
    "Actions and check-ins": ("action", "action_log", "notification"),
    "Report": ("report",),
    "Suggestions": ("suggestions",),
    "AI coach": ("ai",),
    "Notifications": ("inbox", "devices", "events"),
    "Profile and places": ("profile", "places"),
    "Community": ("social", "social_discover", "social_invites", "social_contacts", "social_chat"),
    "Billing": ("billing",),
    "Import, calendar and webhooks": ("data_import", "calendar_feed", "webhooks"),
    "Feedback and telemetry": ("support", "survey", "analytics", "telemetry", "errors", "csp_reports"),
    "Staff": ("support_accounts", "support_admin", "rbac_admin", "flags_admin", "jobs_admin", "analytics_admin",
              "social_moderation", "suggestions_admin"),
    "Development only": ("dev_email",),
}

# Environment variables with a useful default; every other variable a request uses is added empty.
DEFAULTS = {"baseUrl": "http://localhost:8000", "eventsUrl": "http://localhost:8001", "token": "",
            "email": "alex@example.com", "password": "", "userId": ""}
SECRETS = {"token", "password", "newPassword", "refreshToken", "mfaToken", "emailToken", "googleCredential", "recoveryCode",
           "calendarToken", "storageToken", "avatarToken", "unsubscribeToken"}
RUNTIME = {"today", "tomorrow", "nextMonth", "altcha"}      # set by the scripts below, not in the environment

# Path parameters: {parameter} is {{parameter}} in camelCase unless listed here (the longest matching prefix wins).
PATH_VALUES = {
    "": {"name": "coresync.csv", "date": "{{today}}", "code": "GOALS_STALE", "entity_id": "_", "use_case": "slip_risk"},
    "/avatars": {"token": "{{avatarToken}}"},
    "/storage": {"token": "{{storageToken}}"},
    "/calendar": {"token": "{{calendarToken}}"},
    "/suggestions": {"key": "health"},
    "/admin": {"user_id": "{{targetUserId}}", "role": "premium"},       # never the caller: some of these suspend or log out
    "/admin/flags": {"key": "new_dashboard"},
    "/admin/roles": {"role_id": "coach"},
    "/admin/social": {"report_id": "{{abuseReportId}}"},
    "/admin/suggestions": {"kind": "values", "template_id": "calm-mornings"},
    "/dev/emails": {"name": "verify_email"},
}

VALUE = {"title": "Health", "template_key": "health", "weight": 5, "color": "#2e7d32"}
GOAL = {"value_id": "{{valueId}}", "title": "Run a half marathon", "weight": 4, "min": "Finish a 10K",
        "mid": "Finish a half marathon", "max": "Finish it under 2 hours", "deadline": "{{nextMonth}}T00:00:00"}
ACTION = {"value_id": "{{valueId}}", "goal_id": "{{goalId}}", "summary": "Morning run", "type": "min", "repeat": True,
          "repeat_rule": "weekly", "weekdays": [0, 1, 2, 3, 4, 5, 6], "duration_minutes": 30, "notify": True,
          "start_date": "{{today}}T07:00:00"}
IMPORT = {"format": "coresync_csv", "content": "value,value_weight,goal,min,action,repeat\n"
                                               "Learning,4,Read 12 books,6 books,Read 20 pages,daily\n"}
PROFILE = {"display_name": "Alex", "bio": "Training for my first half marathon.", "languages": ["en"],
           "intents": ["accountability_partner"], "social": {"invites_from": "matches", "show": {"city": False}}}
FLAG = {"description": "New dashboard, for a tenth of the users", "enabled": True, "rollout": 10}
ROLE = {"name": "Coach", "description": "Premium limits for coaches", "features": {"values.max": {"limit": 50}}, "rank": 5}
TEMPLATE = {"id": "calm-mornings", "category": "health", "suggested_color": "#2a9d8f", "i18n": {
    "en": {"title": "Calm mornings", "description": "A quiet start to the day.", "keywords": ["routine"]},
    "ru": {"title": "Спокойное утро", "description": "Тихое начало дня.", "keywords": ["режим"]},
    "es": {"title": "Mañanas tranquilas", "description": "Un comienzo tranquilo del día.", "keywords": ["rutina"]}}}

BODIES = {
    "POST /auth/token": {"client": "ios", "grant_type": "password"},
    "POST /auth/token/revoke": {"refresh_token": "{{refreshToken}}"},
    "POST /auth/google": {"credential": "{{googleCredential}}", "remember": False},
    "POST /auth/mfa": {"mfa_token": "{{mfaToken}}", "code": "123456"},
    "POST /auth/passkey": {"state": "{{passkeyState}}", "credential": {"id": "…", "rawId": "…", "type": "public-key", "response": {}}},
    "POST /auth/reauth": {"password": "{{password}}"},
    "POST /auth/verify-email": {"token": "{{emailToken}}"},
    "POST /auth/forgot": {"email": "{{email}}"},
    "POST /auth/reset": {"token": "{{emailToken}}", "password": "{{newPassword}}"},
    "POST /auth/reset/check": {"token": "{{emailToken}}"},
    "POST /auth/email-change/confirm": {"token": "{{emailToken}}"},
    "POST /auth/email-change/cancel": {"token": "{{emailToken}}"},
    "POST /users/{user_id}/mfa/enable": {"code": "123456"},
    "POST /users/{user_id}/passkeys": {"name": "My laptop", "state": "{{passkeyState}}",
                                       "credential": {"id": "…", "rawId": "…", "type": "public-key", "response": {}}},
    "PATCH /users/{user_id}/passkeys/{passkey_id}": {"name": "Work laptop"},
    "POST /users": {"name": "Alex Morgan", "email": "{{email}}", "password": "{{password}}", "date_of_birth": "1990-01-01T00:00:00",
                    "agreed_with_terms": True, "subscribed_to_news": False, "language": "en", "altcha": "{{altcha}}"},
    "PATCH /users/{user_id}": {"name": "Alex Morgan", "language": "en", "theme": "dark", "timezone": "Europe/Madrid"},
    "DELETE /users/{user_id}": {"password": "{{password}}"},
    "POST /users/{user_id}/password": {"current_password": "{{password}}", "new_password": "{{newPassword}}"},
    "PUT /users/{user_id}/onboarding": {"status": "in_progress", "step": 2, "value_ids": ["{{valueId}}"], "goal_ids": []},
    "PUT /users/{user_id}/ui-hints": {"dismiss": "goal.targets"},
    "POST /users/{user_id}/consents": {"kind": "ai_suggestions", "granted": True, "source": "settings"},
    "POST /users/{user_id}/avatar/upload-url": {"content_type": "image/png", "size": 20480},
    "POST /users/{user_id}/avatar/confirm": {"upload_id": "{{uploadId}}"},
    "POST /users/{user_id}/values": VALUE,
    "PATCH /users/{user_id}/values/{value_id}": {"weight": 4, "color": "#1565c0"},
    "PUT /users/{user_id}/values/order": {"ids": ["{{valueId}}"]},
    "POST /users/{user_id}/goals": GOAL,
    "PATCH /users/{user_id}/goals/{goal_id}": {"title": "Run a half marathon in spring", "reached": "min"},
    "PUT /users/{user_id}/goals/order": {"value_id": "{{valueId}}", "parent_goal_id": None, "ids": ["{{goalId}}"]},
    "POST /users/{user_id}/actions": ACTION,
    "POST /users/{user_id}/actions/batch": {"actions": [
        {**ACTION, "summary": "Stretch for 10 minutes", "repeat_rule": "daily", "weekdays": None, "duration_minutes": 10},
        {**ACTION, "summary": "Buy running shoes", "repeat": False, "repeat_rule": None, "weekdays": None}]},
    "PATCH /users/{user_id}/actions/{action_id}": {"summary": "Easy morning run", "duration_minutes": 45},
    "PATCH /users/{user_id}/actions/{action_id}/notifications": {"mode": 1},
    "POST /users/{user_id}/actions/{action_id}/pause": {"until": "{{nextMonth}}"},
    "POST /users/{user_id}/pause": {"until": "{{nextMonth}}"},
    "POST /users/{user_id}/actions/{action_id}/logs": {"date": "{{today}}", "status": "done", "note": "5 km, felt good"},
    "POST /users/{user_id}/reports": {"trigger": "review", "focus_goal_ids": ["{{goalId}}"]},
    "POST /users/{user_id}/report/simulate": {"changes": [{"type": "set_value_weight", "value_id": "{{valueId}}", "weight": 3},
                                                          {"type": "add_weekly_action", "value_id": "{{valueId}}"}]},
    "PUT /users/{user_id}/insights/{code}/{entity_id}/dismiss": {"until": "{{nextMonth}}T00:00:00Z"},
    "POST /users/{user_id}/suggestions/events": {"events": [{"kind": "goal", "template_id": "health.walk-daily",
                                                             "event": "accepted", "lang": "en"}]},
    "POST /users/{user_id}/ai/goal-sharpening": {"value_id": "{{valueId}}", "title": "Get fit", "lang": "en"},
    "POST /users/{user_id}/ai/quick-add": {"text": "Run 5 km every Monday at 7am", "lang": "en"},
    "POST /users/{user_id}/ai/report-explanation": {"value_id": "{{valueId}}", "lang": "en"},
    "POST /users/{user_id}/inbox/restore": {"batch": "{{clearedBatch}}"},
    "PATCH /users/{user_id}/notification-preferences": {
        "types": {"reminder.due": {"push": True, "email": "daily"}}, "quiet_hours": {"start": "22:00", "end": "07:00"},
        "morning_summary": "07:30"},
    "POST /users/{user_id}/devices": {"platform": "ios", "token": "example-push-token-0123456789", "app_version": "1.0.0", "locale": "en"},
    "PATCH /users/{user_id}/profile": PROFILE,
    "POST /users/{user_id}/profile/preview": PROFILE,
    "POST /social/blocks": {"user_ref": "{{cardId}}"},
    "POST /social/reports": {"target_ref": "{{cardId}}", "context": "card", "reason": "spam", "note": "Advertising in the bio"},
    "POST /social/invites": {"candidate_ref": "{{cardId}}", "preset_id": "accountability"},
    "POST /social/conversations/{conversation_id}/messages": {"body": "Hi! Shall we check in every Sunday?"},
    "POST /billing/checkout-session": {"plan": "premium", "interval": "month", "currency": "eur", "immediate_start": True},
    "POST /billing/webhook": {"id": "evt_example", "type": "customer.subscription.updated", "data": {"object": {"id": "sub_example"}}},
    "POST /users/{user_id}/import": IMPORT,
    "POST /users/{user_id}/import/preview": IMPORT,
    "POST /users/{user_id}/webhooks": {"url": "https://example.com/coresync", "events": ["action.completed", "goal.achieved"],
                                       "description": "Log to my journal"},
    "PATCH /users/{user_id}/webhooks/{webhook_id}": {"events": ["report.ready"], "active": True},
    "POST /support/tickets": {"type": "bug", "subject": "Report doesn't load", "body": "The report page stays empty after a check-in.",
                              "context": {"route": "/app/report"}},
    "POST /users/{user_id}/survey": {"survey": "nps", "trigger": "tenure", "action": "answered", "score": 9},
    "POST /events": {"anonymous_id": "3f0c2a9e-example", "locale": "en", "theme": "dark",
                     "events": [{"name": "onboarding_step_viewed", "props": {"step": "values"}}]},
    "POST /telemetry/vitals": {"route_group": "today", "metrics": {"LCP": 1820.4, "INP": 96, "CLS": 0.02, "TTFB": 310.7}},
    "POST /client-errors": {"type": "TypeError", "message": "x is undefined", "stack": "TypeError: x is undefined\n  at Report.js:10:5",
                            "route": "/app/report", "release": "1.0.0"},
    "POST /csp-reports": {"csp-report": {"document-uri": "https://example.com/app", "violated-directive": "script-src",
                                         "effective-directive": "script-src", "blocked-uri": "https://evil.example/x.js"}},
    "PATCH /admin/tickets/{ticket_id}": {"status": "resolved"},
    "POST /admin/tickets/{ticket_id}/replies": {"body": "Thanks for the report: it's fixed now."},
    "POST /admin/users/{user_id}/verification-email": {"reason": "Asked in a support ticket"},
    "POST /admin/users/{user_id}/roles": {"role": "premium", "note": "Beta tester", "expires_at": "{{nextMonth}}T00:00:00Z"},
    "PUT /admin/users/{user_id}/cohorts": {"cohorts": ["beta"]},
    "POST /admin/users/{user_id}/suspend": {"action": "suspend", "days": 7, "reason": "Repeated spam invites"},
    "PATCH /admin/social/reports/{report_id}": {"status": "reviewing"},
    "POST /admin/roles": {"_id": "coach", **ROLE},
    "PUT /admin/roles/{role_id}": ROLE,
    "PATCH /admin/roles/{role_id}/features": {"reports.compare": {"enabled": True}},
    "PUT /admin/settings": {"default_role": "free"},
    "POST /admin/flags": {"_id": "new_dashboard", **FLAG},
    "PUT /admin/flags/{key}": FLAG,
    "PATCH /admin/flags/{key}": {"rollout": 50},
    "POST /admin/suggestions/{kind}": TEMPLATE,
    "PUT /admin/suggestions/{kind}/{template_id}": TEMPLATE,
    "POST /admin/suggestions/import": {"dry_run": True},
}

# Query parameters. A name starting with "-" is optional: listed in Postman, but switched off.
PAGE = {"-limit": "50", "-cursor": ""}
SPAN = {"-from": "{{today}}", "-to": "{{today}}"}
QUERIES = {
    "GET /app-config": {"platform": "ios", "version": "1.0.0"},
    "GET /users/{user_id}/values": {**PAGE, "-archived": "true"},
    "GET /users/{user_id}/goals": {**PAGE, "-archived": "true"},
    "GET /users/{user_id}/actions": {**PAGE, "-archived": "true"},
    "GET /users/{user_id}/action-logs": {**SPAN, "-action_id": "{{actionId}}"},
    "GET /users/{user_id}/follow-through": {"days": "7"},
    "GET /users/{user_id}/missed-occurrences": {"days": "7"},
    "GET /users/{user_id}/reports": {"-limit": "20", "-before": "{{today}}T00:00:00Z"},
    "GET /users/{user_id}/reports/compare": {"a": "{{reportId}}", "b": "{{otherReportId}}"},
    "GET /users/{user_id}/reports/why": {"-a": "{{reportId}}", "-b": "{{otherReportId}}"},
    "GET /users/{user_id}/inbox": {"-limit": "20", "-unread": "true", "-cursor": ""},
    "GET /users/{user_id}/survey": {"context": "app"},
    "GET /users/{user_id}/suggestions/goals": {"value_id": "{{valueId}}", "-lang": "en", "-horizon": "ongoing", "-limit": "5"},
    "GET /users/{user_id}/suggestions/actions": {"goal_id": "{{goalId}}", "-level": "min", "-lang": "en", "-limit": "5"},
    "GET /suggestions/values": {"lang": "en", "-category": "health", "-q": "calm"},
    "GET /suggestions/values/{key}": {"lang": "en"},
    "GET /users/{user_id}/ai/reflection": {"-lang": "en"},
    "GET /users/{user_id}/ai/reschedule": {"-lang": "en"},
    "GET /users/{user_id}/ai/slip-risk": {"-lang": "en"},
    "GET /places": {"q": "Madrid", "-country": "ES", "-lang": "en"},
    "GET /places/{place_id}": {"-lang": "en"},
    "GET /social/invites": {"box": "received"},
    "GET /social/matches": {"-cursor": ""},
    "GET /social/conversations/{conversation_id}/messages": {"-before": "", "-after": ""},
    "GET /email/unsubscribe": {"t": "{{unsubscribeToken}}"},
    "POST /email/unsubscribe": {"t": "{{unsubscribeToken}}"},
    "GET /events/stream": {"-last_event_id": ""},
    "GET /admin/accounts": {"email": "{{email}}", "reason": "Asked in a support ticket"},
    "GET /admin/audit": {"-actor": "user:{{userId}}", "-target": "{{targetUserId}}", "-target_type": "user",
                         "-action": "role.update", **SPAN, "-limit": "50"},
    "GET /admin/csp-reports": {"-directive": "script-src", "-sort": "count", "-limit": "50", "-skip": "0"},
    "GET /admin/errors": {"-source": "frontend", "-sort": "count", "-limit": "50", "-skip": "0"},
    "GET /admin/flags/{key}/evaluate": {"-user_id": "{{targetUserId}}"},
    "GET /admin/jobs/failed": {"-limit": "50", "-queue": "default"},
    "GET /admin/metrics": {"-days": "30", **SPAN},
    "GET /admin/metrics.csv": {"-days": "30", **SPAN},
    "GET /admin/social/reports": {"-status": "open", "-target_user": "{{targetUserId}}", "-limit": "50"},
    "GET /admin/suggestions/{kind}": {"-active": "true", "-q": "health", "-limit": "50", "-skip": "0"},
    "GET /admin/tickets": {"-status": "open", "-type": "bug", "-assignee": "none", "-email": "{{email}}", "-limit": "50"},
    "DELETE /admin/users/{user_id}/mfa": {"reason": "Identity checked in a support ticket"},
    "DELETE /admin/users/{user_id}/sessions": {"-note": "Reported account takeover"},
    "DELETE /admin/users/{user_id}/roles/{role}": {"-note": "Beta ended"},
    "GET /dev/emails/{name}": {"lang": "en", "-format": "text"},
}

# Names where the spec's summary and the function name are both unclear outside their module.
NAMES = {
    "POST /auth/google": "Log in with Google", "POST /auth/login": "Log in", "POST /auth/logout": "Log out",
    "POST /auth/logout-all": "Log out everywhere", "POST /auth/mfa": "Log in: second step", "POST /auth/passkey": "Log in with a passkey",
    "POST /auth/passkey/options": "Passkey login options", "POST /auth/reauth": "Confirm it's you (recent login)",
    "POST /auth/refresh": "Refresh the session (cookie)", "POST /auth/token": "Native app: log in or refresh",
    "POST /auth/token/revoke": "Native app: log out", "GET /auth/challenge": "Sign-up challenge (ALTCHA)",
    "GET /users/{user_id}/mfa": "Two-step: status", "DELETE /users/{user_id}/mfa": "Two-step: turn off",
    "POST /users/{user_id}/mfa/setup": "Two-step: set up", "POST /users/{user_id}/mfa/enable": "Two-step: turn on",
    "POST /users/{user_id}/mfa/recovery-codes": "Two-step: new recovery codes",
    "POST /users/{user_id}/passkeys": "Register a passkey", "POST /users/{user_id}/passkeys/options": "Passkey registration options",
    "PATCH /users/{user_id}/passkeys/{passkey_id}": "Rename a passkey", "DELETE /users/{user_id}/passkeys/{passkey_id}": "Remove a passkey",
    "DELETE /users/{user_id}/pending-email": "Cancel email change", "POST /users": "Sign up",
    "GET /email/unsubscribe": "Unsubscribe page", "POST /email/unsubscribe": "Unsubscribe in one click",
    "GET /storage/{token}": "Download a file", "PUT /storage/{token}": "Upload a file",
    "POST /users/{user_id}/avatar/upload-url": "Get avatar upload URL", "POST /users/{user_id}/avatar/confirm": "Confirm avatar upload",
    "GET /calendar/{token}.ics": "Calendar feed (ICS)", "GET /users/{user_id}/calendar-feed": "Get calendar feed URL",
    "POST /users/{user_id}/calendar-feed": "Create calendar feed URL", "DELETE /users/{user_id}/calendar-feed": "Revoke calendar feed URL",
    "POST /social/matches/{card_id}/dismiss": "Dismiss a match", "GET /social/badge": "Community badge",
    "GET /users/{user_id}/ai/reflection": "Coach: reflection question", "GET /users/{user_id}/ai/reschedule": "Coach: better times",
    "GET /users/{user_id}/ai/slip-risk": "Coach: actions at risk", "GET /users/{user_id}/ai/weekly-summary": "Coach: weekly summary",
    "POST /users/{user_id}/pause": "Pause everything", "POST /users/{user_id}/resume": "Resume everything",
    "GET /admin/metrics": "KPI metrics", "GET /admin/metrics.csv": "KPI metrics (CSV)",
}

SESSION = {"token": "token", "userId": "_id", "mfaToken": "mfa_token", "refreshToken": "refresh_token"}
# Values a response gives to later requests: environment variable -> path in the JSON ("url/" = the last part of that URL).
SAVES = {
    "POST /users": SESSION, "POST /auth/login": SESSION, "POST /auth/token": SESSION, "POST /auth/mfa": SESSION,
    "POST /auth/google": SESSION, "POST /auth/passkey": SESSION, "POST /auth/refresh": SESSION, "POST /auth/reset": SESSION,
    "POST /users/{user_id}/password": SESSION,
    "POST /auth/passkey/options": {"passkeyState": "state"},
    "POST /users/{user_id}/passkeys/options": {"passkeyState": "state"},
    "POST /users/{user_id}/values": {"valueId": "_id"},
    "POST /users/{user_id}/goals": {"goalId": "_id"},
    "POST /users/{user_id}/actions": {"actionId": "_id"},
    "GET /users/{user_id}/reports": {"reportId": "items.0.id", "otherReportId": "items.1.id"},
    "GET /users/{user_id}/inbox": {"notificationId": "items.0.id"},
    "POST /users/{user_id}/inbox/clear-read": {"clearedBatch": "batch"},
    "POST /users/{user_id}/inbox/clear-all": {"clearedBatch": "batch"},
    "GET /users/{user_id}/sessions": {"sessionId": "1.id"},       # 0 is this session
    "GET /users/{user_id}/devices": {"deviceId": "items.0._id"},
    "POST /users/{user_id}/devices": {"deviceId": "_id"},
    "POST /users/{user_id}/reports": {"reportId": "id"},
    "POST /users/{user_id}/avatar/upload-url": {"uploadId": "upload_id", "storageToken": "upload.url/"},
    "POST /users/{user_id}/calendar-feed": {"calendarToken": "url/"},
    "GET /users/{user_id}/calendar-feed": {"calendarToken": "url/"},
    "GET /users/{user_id}/passkeys": {"passkeyId": "items.0.id"},
    "POST /users/{user_id}/webhooks": {"webhookId": "_id"},
    "GET /users/{user_id}/webhooks/{webhook_id}/deliveries": {"deliveryId": "items.0._id"},
    "POST /users/{user_id}/webhooks/{webhook_id}/test": {"deliveryId": "_id"},
    "GET /places": {"placeId": "items.0.id"},
    "GET /social/matches": {"cardId": "items.0.card_id"},
    "GET /social/invites": {"inviteId": "items.0.id"},
    "POST /social/invites": {"inviteId": "id"},
    "POST /social/invites/{invite_id}/accept": {"contactId": "contact_id", "conversationId": "conversation_id"},
    "POST /social/blocks": {"blockId": "id"},
    "GET /social/contacts": {"contactId": "items.0.id"},
    "GET /social/conversations": {"conversationId": "items.0.id"},
    "GET /social/blocks": {"blockId": "items.0.id"},
    "POST /support/tickets": {"ticketId": "_id"},
    "GET /admin/tickets": {"ticketId": "items.0._id"},
    "GET /admin/errors": {"fingerprint": "items.0._id"},
    "GET /admin/jobs/failed": {"failedId": "items.0.id"},
    "GET /admin/social/reports": {"abuseReportId": "items.0._id"},
}

# Public endpoints that do more with a token, and the ones on the events service.
OPTIONAL_TOKEN = {"POST /events", "GET /events/stream"}
EVENTS_SERVICE = {"GET /events/stream", "GET /events/health"}
COOKIE_LOGIN = {"POST /users", "POST /auth/login", "POST /auth/mfa", "POST /auth/google", "POST /auth/passkey", "POST /auth/reauth"}
# Not in the spec: outside /api/v1, or the spec itself.
EXTRA = [("Liveness", "/health/live"), ("Readiness: MongoDB, Redis, migrations", "/health/ready"),
         ("OpenAPI spec", f"{API}/openapi.json"), ("API docs page (API_DOCS=true)", f"{API}/docs")]

DATES_SCRIPT = """\
// Dates for the example bodies: {{today}}, {{tomorrow}}, {{nextMonth}} (YYYY-MM-DD, UTC).
const day = (n) => new Date(Date.now() + n * 864e5).toISOString().slice(0, 10);
pm.variables.set('today', day(0));
pm.variables.set('tomorrow', day(1));
pm.variables.set('nextMonth', day(30));"""

ALTCHA_SCRIPT = """\
// Sign-up needs a solved ALTCHA challenge (proof of work), sent at least 3 seconds after it was issued.
// CryptoJS is a global of the Postman sandbox.
pm.sendRequest(pm.environment.get('baseUrl') + '/api/v1/auth/challenge', (err, res) => {
  if (err) throw err;
  const { algorithm, challenge, salt, signature, maxnumber } = res.json();
  let number = 0;
  while (number <= maxnumber && CryptoJS.SHA256(salt + number).toString() !== challenge) number += 1;
  const solved = JSON.stringify({ algorithm, challenge, salt, signature, number });
  pm.variables.set('altcha', CryptoJS.enc.Base64.stringify(CryptoJS.enc.Utf8.parse(solved)));
  setTimeout(() => {}, 3200);
});"""


def _script(kind, text):
    return {"listen": kind, "script": {"type": "text/javascript", "exec": text.split("\n")}}


def _save_script(saves):
    lines = ["// Keep these for the next requests.",
             "const read = (path) => path.split('.').reduce((o, k) => (o == null ? o : o[k]), pm.response.json());",
             "const keep = (name, value) => { if (value) pm.environment.set(name, value); };"]
    if any(path.endswith("/") for path in saves.values()):
        lines.append("const last = (url) => (url || '').split('/').pop().replace(/\\.ics$/, '');")
    lines.append("if (pm.response.code < 300) {")
    for name, path in saves.items():
        value = f"last(read('{path[:-1]}'))" if path.endswith("/") else f"read('{path}')"
        lines.append(f"  keep('{name}', {value});")
    return "\n".join([*lines, "}"])


def _camel(name):
    head, *rest = name.split("_")
    return head + "".join(part.capitalize() for part in rest)


def _path(path):
    values = {}
    for prefix in sorted((p for p in PATH_VALUES if path.startswith(p)), key=len):
        values |= PATH_VALUES[prefix]
    return re.sub(r"\{(\w+)\}", lambda m: values.get(m[1], "{{" + _camel(m[1]) + "}}"), path)


def _url(base, path, query=()):
    params = [{"key": k.lstrip("-"), "value": v, **({"disabled": True} if k.startswith("-") else {})}
              for k, v in dict(query).items()]
    active = "&".join(f"{p['key']}={p['value']}" for p in params if not p.get("disabled"))
    return {"raw": f"{base}{path}" + (f"?{active}" if active else ""), "host": [base], "path": path.lstrip("/").split("/"),
            **({"query": params} if params else {})}


def _auth(key, op):
    schemes = {name for option in op.get("security", ()) for name in option}
    if "basicAuth" in schemes:
        return {"type": "basic", "basic": [{"key": "username", "value": "{{email}}", "type": "string"},
                                           {"key": "password", "value": "{{password}}", "type": "string"}]}
    if schemes or key in OPTIONAL_TOKEN:
        return None                                 # the collection's bearer {{token}}
    return {"type": "noauth"}


def _name(key, op, method):
    if key in NAMES:
        return NAMES[key]
    summary = op["summary"].rstrip(".")
    if len(summary) <= 55 and "`" not in summary:
        return summary.removesuffix(" route")
    function = op["operationId"].removeprefix(op["tags"][0] + "_").removesuffix(f"_{method}").removesuffix("_route")
    return function.replace("_", " ").capitalize()


def _description(op):
    codes = sorted({code for codes in op.get("x-error-codes", {}).values() for code in codes})
    parts = [op["summary"], op.get("description", ""), "Error codes: " + ", ".join(f"`{c}`" for c in codes) if codes else ""]
    return "\n\n".join(p for p in parts if p)


def _request(path, method, op):
    short = path.removeprefix(API)
    key = f"{method.upper()} {short}"
    body = BODIES.get(key)
    if op.get("requestBody") and body is None:
        raise SystemExit(f"No example body for {key}: add it to BODIES in scripts/postman_collection.py.")
    headers = [{"key": "Content-Type", "value": "application/json"}] if body is not None else []
    if key in COOKIE_LOGIN or any("refreshCookie" in option for option in op.get("security", ())):
        headers.append({"key": "X-CoreSync-Client", "value": "web", "description": "CSRF check of the cookie session"})
    for param in op.get("parameters", ()):
        if param["in"] == "header":
            optional = param["name"] == "If-Match"
            headers.append({"key": param["name"], "value": '"0"' if optional else "{{$guid}}",
                            "description": param.get("description", ""), **({"disabled": True} if optional else {})})
    request = {"method": method.upper(), "header": headers, "description": _description(op),
               "url": _url("{{eventsUrl}}" if key in EVENTS_SERVICE else "{{baseUrl}}", API + _path(short), QUERIES.get(key, ()))}
    if body is not None:
        request["body"] = {"mode": "raw", "raw": json.dumps(body, indent=2, ensure_ascii=False),
                           "options": {"raw": {"language": "json"}}}
    elif key == "PUT /storage/{token}":
        request["header"] = [{"key": "Content-Type", "value": "image/png"}]
        request["body"] = {"mode": "file", "file": {}}
    auth = _auth(key, op)
    if auth:
        request["auth"] = auth
    events = [_script("prerequest", ALTCHA_SCRIPT)] if key == "POST /users" else []
    if key in SAVES:
        events.append(_script("test", _save_script(SAVES[key])))
    return {"name": _name(key, op, method), **({"event": events} if events else {}), "request": request, "response": []}


def build(spec):
    """(collection, environment) for an OpenAPI document that includes the staff routes."""
    folder_of = {tag: folder for folder, tags in FOLDERS.items() for tag in tags}
    items, keys = {folder: [] for folder in FOLDERS}, set()
    for path in sorted(spec["paths"]):
        for method in METHODS:
            op = spec["paths"][path].get(method)
            if op is None:
                continue
            tag = op["tags"][0]
            if tag not in folder_of:
                raise SystemExit(f"No folder for the tag {tag!r}: add it to FOLDERS in scripts/postman_collection.py.")
            staff = path.startswith(f"{API}/admin/")
            items["Staff" if staff else folder_of[tag]].append(_request(path, method, op))
            keys.add(f"{method.upper()} {path.removeprefix(API)}")
    stale = (set(NAMES) | set(BODIES) | set(QUERIES) | set(SAVES) | OPTIONAL_TOKEN | EVENTS_SERVICE | COOKIE_LOGIN) - keys
    if stale:
        raise SystemExit(f"Examples for routes that don't exist: {', '.join(sorted(stale))}")
    items["App and health"] += [
        {"name": name, "request": {"method": "GET", "header": [], "url": _url("{{baseUrl}}", path), "auth": {"type": "noauth"}},
         "response": []} for name, path in EXTRA]

    collection = {
        "info": {"name": "CoreSync API", "schema": SCHEMA,
                 "description": "Every endpoint of the CoreSync API with an example. Generated by `make api-postman`; how to use it: "
                                "docs/api/postman/README.md."},
        "auth": {"type": "bearer", "bearer": [{"key": "token", "value": "{{token}}", "type": "string"}]},
        "event": [_script("prerequest", DATES_SCRIPT)],
        "item": [{"name": folder, "item": requests} for folder, requests in items.items()],
    }
    used = set(re.findall(r"\{\{(\w+)\}\}", json.dumps(collection["item"]))) - RUNTIME
    names = [*DEFAULTS, *sorted(used - set(DEFAULTS))]
    environment = {"name": "CoreSync local", "_postman_variable_scope": "environment", "values": [
        {"key": n, "value": DEFAULTS.get(n, ""), "type": "secret" if n in SECRETS else "default", "enabled": True} for n in names]}
    return collection, environment


def render(spec):
    """{file name: text} of the two committed files."""
    names = ("CoreSync.postman_collection.json", "CoreSync.postman_environment.json")
    return {name: json.dumps(doc, indent=1, ensure_ascii=False) + "\n" for name, doc in zip(names, build(spec))}


def main(argv):
    if len(argv) > 2:
        print("usage: python -m scripts.postman_collection [out_dir]", file=sys.stderr)
        return 2
    from scripts.dump_openapi import build as dump
    out = Path(argv[1]) if len(argv) == 2 else OUT
    os.makedirs(out, exist_ok=True)
    for name, text in render(dump(include_staff=True)).items():
        (out / name).write_text(text, encoding="utf-8")
        print(out / name)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
