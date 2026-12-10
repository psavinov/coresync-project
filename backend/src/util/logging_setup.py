"""Structured logging, request ids and redaction (plans/11 I-12.11).

* `LOG_FORMAT=json` (default outside dev mode) prints one JSON object per line;
  `text` is easier to read locally.
* Every request gets an id: a valid incoming `X-Request-ID` is reused, otherwise
  one is generated. It's returned in the `X-Request-ID` response header, added
  to JSON error bodies (`request_id`, shown to users as "Error ID") and to every
  log line written while handling the request.
* One access log line per request: method, route, status, latency, user hash.
  The user id is never logged in clear: it's an HMAC with the secret key.
* A redaction filter masks emails, bearer tokens / JWTs and `password=...`-style
  values in every message, before any handler sees it.
"""
import datetime
import hashlib
import hmac
import json
import logging
import re
import time
import uuid

from flask import g, has_request_context, request

REQUEST_ID_HEADER = "X-Request-ID"
_VALID_REQUEST_ID = re.compile(r"^[A-Za-z0-9._-]{8,64}$")

_REDACTIONS = [
    (re.compile(r"(?i)\b(bearer)\s+[A-Za-z0-9._~+/=-]+"), r"\1 [REDACTED]"),
    (re.compile(r"\beyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+"), "[JWT]"),
    (re.compile(r"(?i)\b(password|passwd|secret|token|api[_-]?key|authorization)(\"?\s*[:=]\s*\"?)[^\s\",;&]+"),
     r"\1\2[REDACTED]"),
    (re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"), "[EMAIL]"),
]


def redact(text):
    for pattern, replacement in _REDACTIONS:
        text = pattern.sub(replacement, text)
    return text


class RedactionFilter(logging.Filter):
    """Masks secrets and emails in the final message and in exception text."""

    def filter(self, record):
        try:
            message = record.getMessage()
        except Exception:  # malformed args: leave the record alone
            return True
        record.msg, record.args = redact(message), None
        if record.exc_info and not record.exc_text:
            record.exc_text = logging.Formatter().formatException(record.exc_info)
        if record.exc_text:
            record.exc_text = redact(record.exc_text)
        return True


class RequestContextFilter(logging.Filter):
    """Adds request_id (and route) to records logged during a request."""

    def filter(self, record):
        if has_request_context():
            record.request_id = getattr(g, "request_id", None)
            record.route = request.url_rule.rule if request.url_rule else "<unmatched>"
        return True


class JsonFormatter(logging.Formatter):
    FIELDS = ("request_id", "route", "method", "status", "duration_ms", "user", "event", "details")

    def format(self, record):
        entry = {
            "ts": datetime.datetime.fromtimestamp(record.created, datetime.timezone.utc).isoformat(timespec="milliseconds"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        for field in self.FIELDS:
            value = getattr(record, field, None)
            if value is not None:
                entry[field] = value
        if record.exc_text or record.exc_info:
            entry["exc"] = record.exc_text or self.formatException(record.exc_info)
        return json.dumps(entry, ensure_ascii=False)


TEXT_FORMAT = "%(asctime)s %(levelname)s %(name)s [%(request_id)s] %(message)s"


class _TextFormatter(logging.Formatter):
    def format(self, record):
        if not hasattr(record, "request_id"):
            record.request_id = "-"
        return super().format(record)


def configure_logging(fmt="json", level=logging.INFO):
    """Install one stdout handler on the root logger with redaction + request context."""
    root = logging.getLogger()
    root.setLevel(level)
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter() if fmt == "json" else _TextFormatter(TEXT_FORMAT))
    handler.addFilter(RequestContextFilter())
    handler.addFilter(RedactionFilter())
    handler._coresync = True
    for existing in [h for h in root.handlers if getattr(h, "_coresync", False)]:
        root.removeHandler(existing)
    root.addHandler(handler)
    return handler


def user_hash(user_id, secret):
    return hmac.new(secret.encode(), str(user_id).encode(), hashlib.sha256).hexdigest()[:12]


access_log = logging.getLogger("coresync.access")
security_log = logging.getLogger("coresync.security")


def _count_auth_attempt(event, details):
    """OB-03: sign-in trends from the same choke point. A password/Google login that needs MFA counts once, as the
    MFA step (mfa_totp / mfa_recovery); the first step only logs `login_mfa_required`."""
    from metrics import count
    method = details.get("method")
    if event == "login_succeeded":
        method = {"totp": "mfa_totp", "recovery_code": "mfa_recovery"}.get(details.get("mfa"), method)
        count("auth_attempts_total", method=method, outcome="success")
    elif event == "login_failed":
        method = {"mfa_code": "mfa_totp", "mfa_recovery": "mfa_recovery"}.get(details.get("reason"), method)
        count("auth_attempts_total", method=method, outcome="failure")
    elif event == "login_throttled":
        count("auth_attempts_total", method=method, outcome="throttled")
    elif event == "mfa_throttled":
        count("auth_attempts_total", method="mfa_totp", outcome="throttled")


def security_event(event, user_id=None, level=logging.INFO, **details):
    """One structured security log line (ASVS V16.3, B-021): `event` (e.g. `login_failed`), the pseudonymous
    user hash when known and small non-sensitive `details` (method, reason). Never pass emails or secrets."""
    from flask import current_app
    user = user_hash(user_id, current_app.config["secret_key"]) if user_id and has_request_context() else None
    security_log.log(level, "security %s", event, extra={"event": event, "user": user, "details": details or None})
    from metrics import count
    count("security_events_total", event=event)         # SF-033: the alert rules read it (only when METRICS_ENABLED)
    _count_auth_attempt(event, details)


def init_request_logging(app):
    @app.before_request
    def assign_request_id():
        incoming = request.headers.get(REQUEST_ID_HEADER, "")
        g.request_id = incoming if _VALID_REQUEST_ID.match(incoming) else uuid.uuid4().hex
        g.request_started = time.monotonic()

    @app.after_request
    def finish_request(response):
        request_id = getattr(g, "request_id", None)
        if request_id:
            response.headers[REQUEST_ID_HEADER] = request_id
            if response.status_code >= 400 and response.mimetype == "application/json":
                _add_request_id_to_error(response, request_id)
        started = getattr(g, "request_started", None)
        user = getattr(g, "current_user", None)
        # The route template, not the path: paths contain user ids.
        route = request.url_rule.rule if request.url_rule else "<unmatched>"
        access_log.info("%s %s %s", request.method, route, response.status_code, extra={
            "method": request.method,
            "status": response.status_code,
            "duration_ms": round((time.monotonic() - started) * 1000, 1) if started else None,
            "user": user_hash(user["_id"], app.config["secret_key"]) if user else None,
        })
        return response


def _add_request_id_to_error(response, request_id):
    try:
        data = json.loads(response.get_data(as_text=True))
    except ValueError:
        return
    if isinstance(data, dict) and "error" in data and "request_id" not in data:
        data["request_id"] = request_id
        response.set_data(json.dumps(data))
