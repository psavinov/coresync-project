"""In-house error tracking (plans/11 I-12.12).

Backend exceptions, worker job failures and frontend errors all land in the
`error_events` collection, grouped by a fingerprint:

* one document per fingerprint: type, message, stack (frontend stacks are
  de-minified with the build's source maps), count, first/last seen, the last
  few request ids, route or job name, release;
* `expires_at` is pushed 90 days past the last occurrence (TTL index), so
  groups that stop happening disappear by themselves;
* the first occurrence of a fingerprint emails `ERROR_ALERT_EMAIL` (through
  the EmailSender, via the worker when Redis is configured).

Everything is redacted with the logging redaction rules (no emails, tokens or
passwords) and recording never raises: error tracking must not cause errors.
"""
import datetime
import hashlib
import logging
import os
import re
import traceback

from flask import current_app, g, has_app_context, has_request_context, request

from util.logging_setup import redact, user_hash
from util.time_util import utcnow

log = logging.getLogger(__name__)

COLLECTION = "error_events"
RETENTION = datetime.timedelta(days=90)
SOURCES = ("backend", "worker", "frontend")
MAX_MESSAGE = 1000
MAX_STACK = 16_000
MAX_FRAMES = 50
KEEP_REQUEST_IDS = 5
SOURCEMAPS_EXTENSION_KEY = "coresync_sourcemaps"

SRC_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

_NORMALIZE = [
    (re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", re.I), "<uuid>"),
    (re.compile(r"\b[0-9a-f]{16,}\b", re.I), "<hex>"),
    (re.compile(r"(['\"`]).*?\1"), "<str>"),
    (re.compile(r"\d+"), "<n>"),
]
# Bundle names carry a content hash that changes every deploy: index-3fa9c1b2.js -> index.js
_BUNDLE_HASH = re.compile(r"-[A-Za-z0-9_-]{8}(?=\.m?js$)")
_JS_FRAME = re.compile(r"^\s*(?:at\s+(?:(?P<fn>.+?)\s+\()?|(?P<fn2>[^@]*)@)?(?P<url>\S+?):(?P<line>\d+):(?P<col>\d+)\)?\s*$")
# SF-009: _JS_FRAME backtracks cubically over long whitespace runs (a 3,000-space line took 14 s); one space per run
# keeps every frame's url/line/column the same and makes the match linear.
_WHITESPACE_RUN = re.compile(r"\s+")


def normalize_message(message):
    text = (message or "")[:300]
    for pattern, replacement in _NORMALIZE:
        text = pattern.sub(replacement, text)
    return text


def fingerprint(source, error_type, frames, message=None):
    """Stable group key: type + top in-app frames (file + function, no line numbers,
    so edits elsewhere in a file don't split a group) + normalised message when given."""
    parts = [source, error_type or "Error"]
    if message is not None:
        parts.append(normalize_message(message))
    in_app = [f for f in frames if f.get("in_app")] or frames
    for frame in in_app[:5]:
        parts.append(f"{frame.get('file')}:{frame.get('function')}")
    return hashlib.sha1("\n".join(parts).encode(), usedforsecurity=False).hexdigest()


# --- backend / worker exceptions ---------------------------------------------------------

def python_frames(exc):
    frames = []
    for summary in traceback.extract_tb(exc.__traceback__)[-MAX_FRAMES:]:
        path = os.path.abspath(summary.filename)
        in_app = path.startswith(SRC_DIR + os.sep)
        frames.append({
            "file": os.path.relpath(path, SRC_DIR) if in_app else os.path.basename(path),
            "function": summary.name,
            "line": summary.lineno,
            "in_app": in_app,
        })
    frames.reverse()   # innermost first, like JS stacks
    return frames


def capture_exception(exc, source="backend", context=None):
    """Record a Python exception. Returns the fingerprint (or None if recording failed)."""
    try:
        frames = python_frames(exc)
        error_type = f"{type(exc).__module__}.{type(exc).__qualname__}".removeprefix("builtins.")
        stack = "".join(traceback.format_exception(type(exc), exc, exc.__traceback__))
        event = {"source": source, "type": error_type, "message": str(exc), "stack": stack, "frames": frames}
        event.update(context or {})
        if has_request_context():
            event.setdefault("route", request.url_rule.rule if request.url_rule else "<unmatched>")
            event.setdefault("method", request.method)
            event.setdefault("request_id", getattr(g, "request_id", None))
            user = getattr(g, "current_user", None)
            if user:
                event.setdefault("user", user_hash(user["_id"], current_app.config["secret_key"]))
        return record_event(event, fingerprint(source, error_type, frames))
    except Exception:  # never let tracking break the error path
        log.warning("Could not record error event", exc_info=True)
        return None


# --- frontend errors ---------------------------------------------------------------------

def _bundle_name(url):
    path = re.sub(r"[?#].*$", "", url or "")
    return path.rsplit("/", 1)[-1]


def parse_js_stack(stack):
    """Chrome (`at fn (url:line:col)`) and Firefox/Safari (`fn@url:line:col`) frames."""
    frames = []
    for raw in (stack or "").splitlines():
        match = _JS_FRAME.match(_WHITESPACE_RUN.sub(" ", raw))
        if not match:
            continue
        function = (match.group("fn") or match.group("fn2") or "").strip() or "<anonymous>"
        frames.append({
            "file": _bundle_name(match.group("url")),
            "function": function.removeprefix("async "),
            "line": int(match.group("line")),
            "column": int(match.group("col")),
            "in_app": True,
        })
        if len(frames) >= MAX_FRAMES:
            break
    return frames


def get_sourcemaps(app=None):
    from util.sourcemaps import SourceMapStore
    app = app or current_app._get_current_object()
    store = app.extensions.get(SOURCEMAPS_EXTENSION_KEY)
    if store is None:
        store = app.extensions[SOURCEMAPS_EXTENSION_KEY] = SourceMapStore(app.config.get("sourcemap_dir"))
    return store


def symbolicate(frames, store):
    """Replace minified positions with original ones where a source map is available."""
    mapped = []
    for frame in frames:
        frame = dict(frame)
        smap = store.get(frame["file"])
        original = smap.lookup(frame["line"], frame["column"] - 1) if smap else None
        if original and original["source"]:
            frame["minified"] = {"file": frame["file"], "function": frame["function"],
                                 "line": frame["line"], "column": frame["column"]}
            source = re.sub(r"^(\.\./)+", "", original["source"])
            frame.update(file=source, line=original["line"], column=original["column"],
                         function=original["name"] or frame["function"],
                         in_app="node_modules/" not in source)
        else:
            frame["file"] = _BUNDLE_HASH.sub("", frame["file"])
        mapped.append(frame)
    return mapped


def format_js_stack(error_type, message, frames):
    lines = [f"{error_type}: {message}"]
    lines += [f"    at {f['function']} ({f['file']}:{f['line']}:{f.get('column', 0)})" for f in frames]
    return "\n".join(lines)


def capture_client_error(payload, user=None):
    """Record a frontend error report (already validated). Returns the fingerprint."""
    frames = symbolicate(parse_js_stack(payload.get("stack")), get_sourcemaps())
    error_type = payload.get("type") or "Error"
    message = payload.get("message") or ""
    event = {
        "source": "frontend",
        "type": error_type,
        "message": message,
        "stack": format_js_stack(error_type, message, frames) if frames else (payload.get("stack") or ""),
        "frames": frames,
        "route": payload.get("route"),
        "release": payload.get("release"),
        "request_id": payload.get("request_id") or getattr(g, "request_id", None),
        "user_agent": (request.headers.get("User-Agent") or "")[:300] if has_request_context() else None,
    }
    if user:
        event["user"] = user_hash(user["_id"], current_app.config["secret_key"])
    return record_event(event, fingerprint("frontend", error_type, frames, message))


# --- storage + alert ---------------------------------------------------------------------

def record_event(event, fp, db=None):
    from db.connection import get_db
    db = db if db is not None else get_db()
    now = utcnow()
    message = redact(str(event.get("message") or ""))[:MAX_MESSAGE]
    stack = redact(str(event.get("stack") or ""))[-MAX_STACK:]
    last = {k: event.get(k) for k in ("route", "method", "release", "user", "user_agent", "job") if event.get(k)}
    update = {
        "$setOnInsert": {"_id": fp, "source": event["source"], "type": event.get("type"), "first_seen": now},
        "$set": {"message": message, "stack": stack, "frames": event.get("frames") or [],
                 "last_seen": now, "expires_at": now + RETENTION, "last": last},
        "$inc": {"count": 1},
    }
    if event.get("request_id"):
        update["$push"] = {"request_ids": {"$each": [event["request_id"]], "$slice": -KEEP_REQUEST_IDS}}
    if event.get("route") or event.get("job"):
        update["$addToSet"] = {"routes": event.get("route") or f"job:{event['job']}"}
    before = db[COLLECTION].find_one_and_update({"_id": fp}, update, upsert=True)
    from metrics import count
    count("frontend_errors_total", source=event["source"])       # OB-08: source only, never message, route or user
    if before is None:
        log.error("New error group %s: %s %s", fp[:12], event.get("type"), message[:200])
        alert_new_error(fp, event["source"], event.get("type"), message, last.get("route") or event.get("route"),
                        event.get("request_id"))
    return fp


def alert_new_error(fp, source, error_type, message, route, request_id):
    try:
        to = current_app.config.get("error_alert_email") if has_app_context() else None
        if not to:
            return
        from dramatiq.brokers.stub import StubBroker
        from jobs import enqueue, runtime
        from jobs.alerts import send_error_alert
        args = (to, fp, source, error_type, message, route, request_id)
        if isinstance(runtime.broker, StubBroker):
            send_alert(*args)
        else:
            enqueue(send_error_alert, *args)
    except Exception:
        log.warning("Could not send the new-error alert", exc_info=True)


def send_alert(to, fp, source, error_type, message, route, request_id):
    from email_delivery import EmailMessage, get_email_sender
    text = "\n".join([
        "A new error group was recorded.",
        "",
        f"Source:     {source}",
        f"Type:       {error_type}",
        f"Message:    {message}",
        f"Route/job:  {route or '-'}",
        f"Request ID: {request_id or '-'}",
        f"Group:      GET /api/v1/admin/errors/{fp}",
        "",
        "Only the first occurrence is emailed; later ones are counted in the group.",
    ])
    get_email_sender().send_message(EmailMessage(
        to=to, subject=f"[CoreSync] New {source} error: {error_type}"[:150], text=text, category="alert"))
