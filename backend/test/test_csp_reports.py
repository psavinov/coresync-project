"""CSP violation reports (plans/11 I-13.03)."""
import json

import pytest

from conftest import APP, auth, insert_user
from helpers import body
from util.csp_reports import clean_url, parse_reports

LEGACY = {"csp-report": {
    "document-uri": "https://app.coresync.me/reset-password?token=secret-token#x",
    "referrer": "",
    "violated-directive": "script-src-elem",
    "effective-directive": "script-src-elem",
    "original-policy": "default-src 'self'; script-src 'self'",
    "disposition": "enforce",
    "blocked-uri": "https://evil.example/x.js?u=me@example.com",
    "line-number": 12,
    "column-number": "7",
    "source-file": "https://app.coresync.me/assets/index-AbC123xy.js",
    "status-code": 200,
    "script-sample": "",
}}

REPORTING_API = [
    {"type": "csp-violation", "age": 10, "url": "https://app.coresync.me/app", "user_agent": "UA",
     "body": {"documentURL": "https://app.coresync.me/app", "blockedURL": "inline",
              "effectiveDirective": "style-src-elem", "disposition": "report", "sample": "color:red" * 10,
              "lineNumber": 3, "columnNumber": 1, "sourceFile": "https://app.coresync.me/app"}},
    {"type": "deprecation", "body": {"id": "x"}},                 # other report types are ignored
]


def post(client, payload, content_type="application/csp-report"):
    data = payload if isinstance(payload, (str, bytes)) else json.dumps(payload)
    return client.post("/api/v1/csp-reports", data=data, content_type=content_type,
                       headers={"User-Agent": "Mozilla/5.0 test"})


def test_legacy_report_is_recorded_without_query_strings(client, db):
    assert post(client, LEGACY).status_code == 204
    doc = db.csp_reports.find_one()
    assert doc["directive"] == "script-src-elem"
    assert doc["blocked"] == "https://evil.example/x.js"
    assert doc["document"] == "https://app.coresync.me/reset-password"     # no token
    assert doc["source_file"] == "https://app.coresync.me/assets/index-AbC123xy.js"
    assert doc["count"] == 1 and doc["last"]["line"] == 12 and doc["last"]["column"] == 7
    assert doc["last"]["disposition"] == "enforce" and doc["last"]["user_agent"] == "Mozilla/5.0 test"
    assert "secret" not in json.dumps(doc, default=str) and "@" not in json.dumps(doc, default=str)


def test_reporting_api_batch_and_grouping(client, db):
    assert post(client, REPORTING_API, "application/reports+json").status_code == 204
    assert post(client, REPORTING_API, "application/reports+json").status_code == 204
    docs = list(db.csp_reports.find())
    assert len(docs) == 1
    assert docs[0]["directive"] == "style-src-elem" and docs[0]["blocked"] == "inline"
    assert docs[0]["count"] == 2 and docs[0]["last"]["disposition"] == "report"
    assert len(docs[0]["last"]["sample"]) == 40


def test_junk_is_ignored_or_rejected(client, db):
    assert post(client, "not json").status_code == 400
    assert post(client, {"hello": "world"}).status_code == 204
    assert post(client, {"csp-report": {"document-uri": "https://a.b/"}}).status_code == 204    # no directive
    assert post(client, "x" * (65 * 1024)).status_code == 413
    # Only real directive names are kept (they're logged): found by the ZAP scan (I-13.16).
    for junk in ("img-src\nFAKE LOG LINE", "<script>", "@", "img-src\n"):
        assert post(client, {"csp-report": {"effective-directive": junk, "blocked-uri": "https://x/"}}).status_code == 204
    assert db.csp_reports.count_documents({}) == 0


def test_anonymous_and_rate_limited(db):
    from app_factory import create_app
    limited = create_app({"RATELIMIT_ENABLED": True, "TESTING": True}).test_client()
    codes = [post(limited, LEGACY).status_code for _ in range(61)]
    assert codes[:60] == [204] * 60 and codes[60] == 429


@pytest.mark.parametrize("raw, expected", [
    ("https://u:p@a.example:8443/p/q?x=1#f", "https://a.example:8443/p/q"),
    ("data:image/png;base64,AAAA", "data:"),
    ("chrome-extension://abc/script.js", "chrome-extension:"),
    ("eval", "eval"),
    ("/relative?x=1", "/relative"),
    ("", ""),
    ("/x\nFAKE LOG LINE", ""),
])
def test_clean_url(raw, expected):
    assert clean_url(raw) == expected


def test_parse_caps_reports_per_request():
    many = [{"type": "csp-violation", "body": {"effectiveDirective": "img-src", "blockedURL": f"https://x/{i}"}}
            for i in range(50)]
    assert len(parse_reports(many)) == 20


def test_admin_listing(client, db, app):
    post(client, LEGACY)
    post(client, REPORTING_API, "application/reports+json")
    post(client, REPORTING_API, "application/reports+json")
    insert_user(db, user_id="admin", email="admin@example.com", email_verified=True)
    insert_user(db, user_id="someone", email="someone@example.com", email_verified=True)
    app.config["admin_emails"] = "admin@example.com"
    try:
        assert client.get("/api/v1/admin/csp-reports").status_code == 401
        denied = client.get("/api/v1/admin/csp-reports", headers=auth("someone"))
        assert denied.status_code == 403 and denied.mimetype == "application/json"     # I-13.16
        listing = body(client.get("/api/v1/admin/csp-reports?sort=count", headers=auth("admin")))
        assert listing["total"] == 2
        assert listing["items"][0]["directive"] == "style-src-elem" and listing["items"][0]["count"] == 2
        assert "expires_at" not in listing["items"][0]
        only = body(client.get("/api/v1/admin/csp-reports?directive=script-src-elem", headers=auth("admin")))
        assert only["total"] == 1
    finally:
        app.config.pop("admin_emails", None)


def test_route_is_registered_on_the_api_only():
    rules = {r.rule for r in APP.url_map.iter_rules()}
    assert "/api/v1/csp-reports" in rules and "/api/v1/admin/csp-reports" in rules
