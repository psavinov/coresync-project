"""OpenAPI document for the ZAP API scan (plans/11 I-13.16), built from the Flask routes.

Runs inside the API container (scripts/zap-scan.sh pipes it to `python -`): seeds a throwaway, verified user with
a value, goal and action, signs a long-lived access token, and prints one JSON object
`{"user_id", "token", "spec"}`. Path parameters get the seeded ids (so authenticated requests reach real
documents) and the main write endpoints get example bodies, which ZAP's active scan then fuzzes.

Routes that would end the scan's own session (logout, password change, account deletion, session revocation) are
left out; they are covered by the unit tests (test_account_security.py, test_cookie_sessions.py).
"""
import datetime
import json
import os
import re
import sys

sys.path.insert(0, "/app/src")

from pymongo import MongoClient  # noqa: E402

from app_factory import create_app  # noqa: E402
from auth.tokens import issue_token  # noqa: E402

RUN = os.environ.get("ZAP_RUN", "zap")
USER_ID = f"zap-{RUN}"
IDS = {"user_id": USER_ID, "value_id": f"{USER_ID}-v", "goal_id": f"{USER_ID}-g", "action_id": f"{USER_ID}-a",
       "date": "2026-01-05", "code": "LOW_FOLLOW_THROUGH", "entity_id": f"{USER_ID}-g", "key": "health",
       "report_id": "missing", "notification_id": "missing", "session_id": "missing", "fingerprint": "missing",
       "filename": "robots.txt"}
SKIP = {
    ("DELETE", "/users/<user_id>"), ("POST", "/auth/logout"), ("POST", "/auth/logout-all"),
    ("POST", "/users/<user_id>/password"), ("DELETE", "/users/<user_id>/sessions/<session_id>"),
}
BODIES = {
    ("POST", "/auth/login"): {"email": "zap@example.invalid", "password": "wrong-password-123"},
    ("POST", "/auth/forgot"): {"email": "zap@example.invalid"},
    ("POST", "/auth/reset"): {"token": "x" * 43, "password": "A-long-new-passphrase-1"},
    ("POST", "/auth/verify-email"): {"token": "x" * 43},
    ("POST", "/auth/email-change/confirm"): {"token": "x" * 43},
    ("POST", "/auth/email-change/cancel"): {"token": "x" * 43},
    ("POST", "/users"): {"name": "Zap", "email": "zap-new@example.invalid", "password": "A-long-passphrase-1",
                         "agreed_with_terms": True, "subscribed_to_news": False, "date_of_birth": "1990-01-01T00:00:00",
                         "altcha": "x"},
    ("PATCH", "/users/<user_id>"): {"name": "Zap Scan", "location": "Madrid", "language": "en"},
    ("PATCH", "/users/<user_id>/profile"): {"bio": "scan", "display_name": "Zap"},
    ("POST", "/users/<user_id>/values"): {"title": "Scan value", "description": "d", "importance": 3},
    ("PATCH", "/users/<user_id>/values/<value_id>"): {"title": "Scan value", "description": "d"},
    ("PUT", "/users/<user_id>/values/order"): {"order": [IDS["value_id"]]},
    ("POST", "/users/<user_id>/goals"): {"value_id": IDS["value_id"], "title": "Scan goal", "weight": 1},
    ("PATCH", "/users/<user_id>/goals/<goal_id>"): {"title": "Scan goal", "weight": 2},
    ("POST", "/users/<user_id>/actions"): {"goal_id": IDS["goal_id"], "title": "Scan action", "weight": 1,
                                           "frequency": "daily", "start_date": "2026-01-05T00:00:00"},
    ("PATCH", "/users/<user_id>/actions/<action_id>"): {"title": "Scan action"},
    ("POST", "/users/<user_id>/actions/<action_id>/logs"): {"date": "2026-01-05", "status": "done", "note": "n"},
    ("PATCH", "/users/<user_id>/actions/<action_id>/notifications"): {"paused": False},
    ("POST", "/users/<user_id>/consents"): {"kind": "analytics", "granted": False},
    ("PATCH", "/users/<user_id>/notification-preferences"): {"types": {"reminder.due": {"email": "off"}}},
    ("POST", "/users/<user_id>/reports"): {"period": "week"},
    ("POST", "/api/v1/client-errors"): {"type": "Error", "message": "zap", "stack": "", "route": "/app"},
    ("POST", "/api/v1/events"): {"events": [{"name": "page_viewed", "props": {"route": "/app"}}]},
    ("POST", "/api/v1/csp-reports"): {"csp-report": {"effective-directive": "img-src", "blocked-uri": "https://x/"}},
}
QUERIES = {
    "/users/<user_id>/inbox": {"limit": "20", "before": "", "unread": "false"},
    "/users/<user_id>/action-logs": {"from": "2026-01-01", "to": "2026-01-31"},
    "/users/<user_id>/reports/compare": {"a": "missing", "b": "missing"},
    "/email/unsubscribe": {"token": "x" * 43},
    "/api/v1/admin/errors": {"limit": "10", "sort": "count"},
}
PARAM = re.compile(r"<(?:[a-z]+:)?([a-z_]+)>")


def seed(db):
    now = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
    user = {"_id": USER_ID, "name": "Zap", "email": f"{USER_ID}@example.invalid", "source": "CORESYNC",
            "email_verified": True, "agreed_with_terms": True, "subscribed_to_news": False, "token_version": 0,
            "create_date": now, "last_modified_date": now}
    db.users.delete_many({"_id": USER_ID})
    db.users.insert_one(user)
    db.values.insert_one({"_id": IDS["value_id"], "user_id": USER_ID, "title": "Health", "importance": 3,
                          "create_date": now, "last_modified_date": now})
    db.goals.insert_one({"_id": IDS["goal_id"], "user_id": USER_ID, "value_id": IDS["value_id"], "title": "Run",
                         "weight": 1, "create_date": now, "last_modified_date": now})
    db.actions.insert_one({"_id": IDS["action_id"], "user_id": USER_ID, "goal_id": IDS["goal_id"],
                           "value_id": IDS["value_id"], "title": "Morning run", "weight": 1, "frequency": "daily",
                           "start_date": now, "create_date": now, "last_modified_date": now})
    return user


def spec_for(app, server):
    paths = {}
    for rule in app.url_map.iter_rules():
        for method in sorted(rule.methods - {"HEAD", "OPTIONS"}):
            if (method, rule.rule) in SKIP or rule.rule.startswith("/dev/"):
                continue
            path = PARAM.sub(lambda m: "{" + m.group(1) + "}", rule.rule)
            params = [{"name": name, "in": "path", "required": True,
                       "schema": {"type": "string", "example": IDS.get(name, "missing")}}
                      for name in PARAM.findall(rule.rule)]
            if method == "GET":
                params += [{"name": k, "in": "query", "schema": {"type": "string", "example": v}}
                           for k, v in QUERIES.get(rule.rule, {}).items()]
            op = {"operationId": f"{method.lower()}_{rule.endpoint}", "parameters": params,
                  "responses": {"default": {"description": "any"}}}
            body = BODIES.get((method, rule.rule))
            if body is not None or method in ("POST", "PUT", "PATCH"):
                example = body or {}
                op["requestBody"] = {"content": {"application/json": {
                    "schema": {"type": "object", "properties": {k: {"type": _type(v)} for k, v in example.items()}},
                    "example": example}}}
            paths.setdefault(path, {})[method.lower()] = op
    return {"openapi": "3.0.3", "info": {"title": "CoreSync API (ZAP scan)", "version": "local"},
            "servers": [{"url": server}], "paths": paths}


def _type(value):
    return {bool: "boolean", int: "integer", float: "number", list: "array", dict: "object"}.get(type(value), "string")


def main():
    db = MongoClient(os.environ["MONGO_URI"])[os.environ["DATABASE_NAME"]]
    user = seed(db)
    app = create_app({"access_token_minutes": 240})
    with app.app_context():
        token = issue_token(user)
    print(json.dumps({"user_id": USER_ID, "token": token,
                      "spec": spec_for(app, os.environ.get("ZAP_API_URL", "http://api:8000"))}))


if __name__ == "__main__":
    main()
