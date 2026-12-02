"""CSP violation reports (plans/11 I-13.03, plans/13 §13.3).

Browsers POST violations of the SPA's Content-Security-Policy here, in one of two formats:

* legacy `report-uri`: `Content-Type: application/csp-report`, body `{"csp-report": {"document-uri": ...}}`;
* Reporting API `report-to`: `Content-Type: application/reports+json`, body
  `[{"type": "csp-violation", "url": ..., "body": {"documentURL": ..., "effectiveDirective": ...}}]`.

Both are normalised to one shape and grouped in `csp_reports`: one document per (directive, blocked resource,
page, source file), with a count, first/last seen and a sample. Groups expire RETENTION after their last report
(TTL index), like error groups. URLs are cut to origin + path (query strings and fragments can carry reset or
verification tokens), and nothing identifies the user: the endpoint is anonymous.
"""
import datetime
import hashlib
import re
from urllib.parse import urlsplit

COLLECTION = "csp_reports"
RETENTION = datetime.timedelta(days=30)
MAX_REPORTS_PER_REQUEST = 20
MAX_FIELD = 500
DIRECTIVE = re.compile(r"^[a-z-]{1,60}$")    # real directive names only (the value is logged and grouped on)
CONTROL = re.compile(r"[\x00-\x1f\x7f]")
# Keywords browsers put in blocked-uri instead of a URL.
BLOCKED_KEYWORDS = {"inline", "eval", "self", "data", "blob", "wasm-eval", "trusted-types-policy", "trusted-types-sink"}

# Legacy (kebab-case) field -> Reporting API (camelCase) field; we store the camelCase names.
_LEGACY_FIELDS = {
    "document-uri": "documentURL",
    "blocked-uri": "blockedURL",
    "effective-directive": "effectiveDirective",
    "violated-directive": "violatedDirective",
    "original-policy": "originalPolicy",
    "disposition": "disposition",
    "source-file": "sourceFile",
    "line-number": "lineNumber",
    "column-number": "columnNumber",
    "status-code": "statusCode",
    "referrer": "referrer",
    "script-sample": "sample",
}


def _now():
    return datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)


def clean_url(value):
    """Origin + path of a URL (no query string, fragment or credentials); keywords like `inline` pass through."""
    text = str(value or "").strip()[:2000]
    if not text or CONTROL.search(text):     # nothing that could forge a log line
        return ""
    if text in BLOCKED_KEYWORDS:
        return text
    try:
        parts = urlsplit(text)
    except ValueError:
        return ""
    if parts.scheme in ("http", "https", "ws", "wss") and parts.hostname:
        host = parts.hostname + (f":{parts.port}" if parts.port else "")
        return f"{parts.scheme}://{host}{parts.path}"[:MAX_FIELD]
    if parts.scheme:                       # data:, blob:, chrome-extension:, ... keep the scheme only
        return f"{parts.scheme}:"[:MAX_FIELD]
    return text.split("?", 1)[0].split("#", 1)[0][:MAX_FIELD]


def _int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def normalize(raw):
    """One violation (Reporting API `body` or legacy `csp-report`) -> our fields, or None if it isn't one."""
    if not isinstance(raw, dict):
        return None
    data = {(_LEGACY_FIELDS.get(k) or k): v for k, v in raw.items()}
    directive = str(data.get("effectiveDirective") or data.get("violatedDirective") or "").split(" ", 1)[0]
    if not DIRECTIVE.fullmatch(directive):
        return None
    return {
        "directive": directive,
        "blocked": clean_url(data.get("blockedURL")) or "(none)",
        "document": clean_url(data.get("documentURL")),
        "source_file": clean_url(data.get("sourceFile")),
        "line": _int(data.get("lineNumber")),
        "column": _int(data.get("columnNumber")),
        "disposition": "report" if data.get("disposition") == "report" else "enforce",
        "sample": str(data.get("sample") or "")[:40],      # browsers send at most 40 chars of inline code
    }


def parse_reports(payload):
    """Violations in a request body of either format (anything else is ignored)."""
    if isinstance(payload, dict) and "csp-report" in payload:
        items = [payload["csp-report"]]
    elif isinstance(payload, list):
        items = [r.get("body") for r in payload
                 if isinstance(r, dict) and r.get("type") == "csp-violation"]
    else:
        items = []
    return [v for v in (normalize(item) for item in items[:MAX_REPORTS_PER_REQUEST]) if v]


def fingerprint(violation):
    key = "\n".join([violation["directive"], violation["blocked"], violation["document"], violation["source_file"]])
    return hashlib.sha1(key.encode(), usedforsecurity=False).hexdigest()


def record(db, violation, user_agent=None):
    now = _now()
    fp = fingerprint(violation)
    last = {k: violation[k] for k in ("line", "column", "disposition", "sample")}
    if user_agent:
        last["user_agent"] = user_agent[:300]
    db[COLLECTION].update_one(
        {"_id": fp},
        {"$setOnInsert": {"_id": fp, "first_seen": now, "directive": violation["directive"],
                          "blocked": violation["blocked"], "document": violation["document"],
                          "source_file": violation["source_file"]},
         "$set": {"last_seen": now, "expires_at": now + RETENTION, "last": last},
         "$inc": {"count": 1}},
        upsert=True,
    )
    return fp
