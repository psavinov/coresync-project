"""In-house error tracking (plans/11 I-12.12)."""
import datetime
import json

import pytest
from dramatiq import Worker

from conftest import APP, make_admin
from helpers import body
from jobs import enqueue, job
from jobs import runtime as broker_module
from util import error_tracking
from util.sourcemaps import SourceMap, SourceMapStore

_B64 = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"


def vlq(*values):
    out = ""
    for value in values:
        v = (-value << 1) | 1 if value < 0 else value << 1
        while True:
            digit, v = v & 31, v >> 5
            out += _B64[digit | (32 if v else 0)]
            if not v:
                break
    return out


def make_map():
    """Minified line 1: col 10 -> src/App.js:5:3 `handleClick`, col 40 -> src/util/api.js:20:1."""
    mappings = ",".join([vlq(10, 0, 4, 2, 0), vlq(30, 1, 15, -2)])
    return {"version": 3, "file": "index-AbC123xy.js", "sources": ["../../src/App.js", "../../src/util/api.js"],
            "names": ["handleClick"], "mappings": mappings}


@pytest.fixture
def maps_dir(tmp_path, app):
    assets = tmp_path / "assets"
    assets.mkdir()
    (assets / "index-AbC123xy.js.map").write_text(json.dumps(make_map()))
    app.config["sourcemap_dir"] = str(tmp_path)
    app.extensions.pop(error_tracking.SOURCEMAPS_EXTENSION_KEY, None)
    yield tmp_path
    app.config.pop("sourcemap_dir", None)
    app.extensions.pop(error_tracking.SOURCEMAPS_EXTENSION_KEY, None)


@pytest.fixture
def alerts(app, outbox):
    app.config["error_alert_email"] = "ops@example.com"
    yield outbox
    app.config.pop("error_alert_email", None)


CHROME_STACK = """TypeError: Cannot read properties of undefined (reading 'id')
    at Xe (https://app.coresync.me/assets/index-AbC123xy.js:1:11)
    at https://app.coresync.me/assets/index-AbC123xy.js:1:45
    at vendor (https://app.coresync.me/assets/unknown-ZZZ999aa.js:3:7)"""


# --- source maps -------------------------------------------------------------------------

def test_sourcemap_lookup():
    smap = SourceMap(make_map())
    assert smap.lookup(1, 10) == {"source": "../../src/App.js", "line": 5, "column": 3, "name": "handleClick"}
    assert smap.lookup(1, 39)["line"] == 5            # nearest mapping to the left
    assert smap.lookup(1, 44) == {"source": "../../src/util/api.js", "line": 20, "column": 1, "name": None}
    assert smap.lookup(1, 3) is None and smap.lookup(7, 0) is None


def test_sourcemap_store_rejects_paths(maps_dir):
    store = SourceMapStore(str(maps_dir))
    assert store.get("index-AbC123xy.js") is not None
    for bad in ("../index-AbC123xy.js", "assets/index-AbC123xy.js", "x.map", "", None):
        assert store.get(bad) is None
    assert SourceMapStore(None).get("index-AbC123xy.js") is None


def test_parse_js_stack_chrome_and_firefox():
    frames = error_tracking.parse_js_stack(CHROME_STACK + "\nhandle@https://x.test/assets/a-1234567.js?v=1:2:3\n@x.js:1:1")
    assert [(f["file"], f["function"], f["line"], f["column"]) for f in frames] == [
        ("index-AbC123xy.js", "Xe", 1, 11), ("index-AbC123xy.js", "<anonymous>", 1, 45),
        ("unknown-ZZZ999aa.js", "vendor", 3, 7), ("a-1234567.js", "handle", 2, 3), ("x.js", "<anonymous>", 1, 1)]


def test_parse_js_stack_is_linear_on_crafted_whitespace():
    """SF-009: a 20,000-character line of spaces took hours (cubic backtracking) on the public client-errors route."""
    import time
    crafted = "\n".join(["at " + " " * 19_990 + "x", "at " + "\t " * 9_990 + "x x:1:1", "    at   Xe   (" + " " * 5_000])
    started = time.perf_counter()
    assert error_tracking.parse_js_stack(crafted) == []
    assert time.perf_counter() - started < 1
    spaced = error_tracking.parse_js_stack("    at    Xe     (https://x.test/assets/index-AbC123xy.js:1:11)   ")
    assert [(f["file"], f["function"], f["line"], f["column"]) for f in spaced] == [("index-AbC123xy.js", "Xe", 1, 11)]


# --- client errors -----------------------------------------------------------------------

def report(client, **overrides):
    payload = {"type": "TypeError", "message": "Cannot read properties of undefined (reading 'id')",
               "stack": CHROME_STACK, "route": "/values?tab=1", "release": "abc123"}
    payload.update(overrides)
    return client.post("/api/v1/client-errors", json=payload)


def test_client_error_is_demininified_and_grouped(client, db, maps_dir, alerts):
    resp = report(client)
    assert resp.status_code == 202
    fp = body(resp)["id"]
    doc = db.error_events.find_one({"_id": fp})
    assert doc["source"] == "frontend" and doc["count"] == 1
    top = doc["frames"][0]
    assert (top["file"], top["line"], top["column"], top["function"]) == ("src/App.js", 5, 3, "handleClick")
    assert top["minified"]["file"] == "index-AbC123xy.js"
    assert doc["frames"][1]["file"] == "src/util/api.js"
    assert doc["frames"][2]["file"] == "unknown.js"        # unmapped: content hash stripped
    assert "at handleClick (src/App.js:5:3)" in doc["stack"]
    assert doc["routes"] == ["/values"]                    # query string dropped
    assert doc["last"]["release"] == "abc123"
    assert doc["expires_at"] - doc["last_seen"] == datetime.timedelta(days=90)

    # same error, different id in the message and a new deploy -> same group, no second alert
    resp = report(client, message="Cannot read properties of undefined (reading 'name')", release="def456")
    assert body(resp)["id"] == fp
    assert db.error_events.find_one({"_id": fp})["count"] == 2
    assert len(alerts) == 1
    mail = alerts[0]
    assert mail["To"] == "ops@example.com" and "New frontend error: TypeError" in mail["Subject"]
    assert fp in mail.get_content()


def test_different_error_is_a_new_group(client, db, maps_dir, alerts):
    first = body(report(client))["id"]
    second = body(report(client, type="RangeError", message="Invalid time value"))["id"]
    assert first != second and db.error_events.count_documents({}) == 2
    assert len(alerts) == 2


def test_client_error_redacts_and_validates(client, db):
    resp = report(client, message="failed for jane@example.com token=abcdef123456")
    doc = db.error_events.find_one({"_id": body(resp)["id"]})
    assert "jane@example.com" not in doc["message"] and "abcdef123456" not in doc["message"]
    assert report(client, message="x" * 5000).status_code == 400
    assert client.post("/api/v1/client-errors", data="nope", content_type="text/plain").status_code == 400


def test_client_errors_are_rate_limited(client, app):
    app.config["RATELIMIT_ENABLED"] = True
    try:
        statuses = [report(client, message=f"m{i}").status_code for i in range(31)]
    finally:
        app.config["RATELIMIT_ENABLED"] = False
    assert statuses[:30] == [202] * 30 and statuses[30] == 429


# --- backend + worker --------------------------------------------------------------------

def test_unhandled_backend_exception_is_recorded(client, db, app, alerts, monkeypatch):
    def boom():
        raise ValueError("database said no for user 42")
    monkeypatch.setitem(app.view_functions, "ping", boom)
    resp = client.get("/ping", headers={"X-Request-ID": "req-12345678"})
    assert resp.status_code == 500
    doc = db.error_events.find_one({"source": "backend"})
    assert doc["type"] == "ValueError" and doc["routes"] == ["/ping"]
    assert doc["request_ids"] == ["req-12345678"]
    assert doc["frames"][0]["function"] == "boom"
    assert "Traceback" in doc["stack"]
    client.get("/ping")
    assert db.error_events.find_one({"_id": doc["_id"]})["count"] == 2
    assert len(alerts) == 1 and "New backend error" in alerts[0]["Subject"]


def test_capture_never_raises(app, monkeypatch):
    monkeypatch.setattr(error_tracking, "record_event", lambda *a, **k: 1 / 0)
    with app.app_context():
        assert error_tracking.capture_exception(RuntimeError("x")) is None


@job(queue="test-errors", max_retries=0)
def broken_job():
    raise KeyError("missing")


def test_failed_job_is_recorded(db):
    broker = broker_module.broker
    broker_module.set_app(APP)
    broker.flush_all()
    worker = Worker(broker, worker_timeout=50)
    worker.start()
    try:
        enqueue(broken_job, correlation_id="corr-1234")
        broker.join("test-errors", fail_fast=False)
        worker.join()
    finally:
        worker.stop()
        broker.flush_all()
    doc = db.error_events.find_one({"source": "worker"})
    assert doc["type"] == "KeyError" and doc["routes"] == ["job:broken_job"]
    assert doc["request_ids"] == ["corr-1234"]


# --- admin -------------------------------------------------------------------------------

@pytest.fixture
def staff(db):
    return make_admin(db)


def test_admin_list_and_detail(client, db, staff, maps_dir):
    fp = body(report(client))["id"]
    report(client, type="RangeError", message="Invalid time value")
    db.error_events.update_one({"_id": fp}, {"$set": {"count": 10}})

    listing = body(client.get("/api/v1/admin/errors?sort=count", headers=staff))
    assert listing["total"] == 2 and listing["items"][0]["_id"] == fp
    assert "stack" not in listing["items"][0]
    assert body(client.get("/api/v1/admin/errors?source=backend", headers=staff))["total"] == 0

    detail = body(client.get(f"/api/v1/admin/errors/{fp}", headers=staff))
    assert detail["frames"][0]["file"] == "src/App.js"
    assert client.get("/api/v1/admin/errors/nope", headers=staff).status_code == 404


def test_admin_requires_the_admin_role(client, db, user, headers):
    assert client.get("/api/v1/admin/errors").status_code == 401
    assert client.get("/api/v1/admin/errors", headers=headers).status_code == 403   # signed in, no admin.access


@pytest.mark.parametrize("query, expected", [
    ("", (50, 0)), ("?limit=10&offset=30", (10, 30)), ("?limit=0&offset=-5", (1, 0)), ("?limit=999", (100, 0)),
    ("?limit=x&offset=30", (50, 0)), ("?limit=10&offset=x", (50, 0)),
])
def test_admin_list_paging_arguments(client, db, query, expected):
    listing = body(client.get(f"/api/v1/admin/errors{query}", headers=make_admin(db)))
    assert (listing["limit"], listing["offset"]) == expected
