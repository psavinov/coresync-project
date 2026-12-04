"""Structured logging, request ids and redaction (plans/11 I-12.11)."""
import io
import json
import logging

import pytest

from conftest import API_PREFIX
from helpers import body
from util import logging_setup
from util.logging_setup import JsonFormatter, RedactionFilter, RequestContextFilter, redact, user_hash


@pytest.mark.parametrize("raw, leaked", [
    ("login failed for Ada@Example.com", "Ada@Example.com"),
    ("Authorization: Bearer abc.def-123", "abc.def-123"),
    ("token eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJ1MSJ9.c2lnbmF0dXJl here", "eyJhbGciOiJIUzI1NiJ9"),
    ('body {"password": "hunter2"}', "hunter2"),
    ("password=hunter2&x=1", "hunter2"),
    ("secret: s3cr3t", "s3cr3t"),
])
def test_redact_masks_sensitive_values(raw, leaked):
    assert leaked not in redact(raw)


def test_redact_keeps_normal_text():
    assert redact("GET /users/<user_id>/values 200") == "GET /users/<user_id>/values 200"


@pytest.fixture
def captured():
    """A JSON handler like production's, writing to a buffer."""
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(JsonFormatter())
    handler.addFilter(RequestContextFilter())
    handler.addFilter(RedactionFilter())
    root = logging.getLogger()
    root.addHandler(handler)
    old_level = root.level
    root.setLevel(logging.INFO)
    yield lambda: [json.loads(line) for line in stream.getvalue().splitlines()]
    root.removeHandler(handler)
    root.setLevel(old_level)


def test_access_log_line_with_request_id_route_and_user_hash(client, headers, captured):
    resp = client.get("/users/u1/values", headers=headers)
    rid = resp.headers["X-Request-ID"]
    access = [e for e in captured() if e["logger"] == "coresync.access"]
    assert len(access) == 1
    entry = access[0]
    assert entry["request_id"] == rid
    assert entry["route"] == f"{API_PREFIX}/users/<user_id>/values"   # the old path logs as itself (I-15.01)
    assert entry["status"] == 200 and entry["method"] == "GET"
    assert entry["duration_ms"] >= 0
    assert entry["user"] == user_hash("u1", client.application.config["secret_key"])
    assert "u1" not in json.dumps(entry)


def test_incoming_request_id_is_reused_if_valid(client):
    assert client.get("/ping", headers={"X-Request-ID": "abc-12345678"}).headers["X-Request-ID"] == "abc-12345678"
    generated = client.get("/ping", headers={"X-Request-ID": "bad id with spaces"}).headers["X-Request-ID"]
    assert generated != "bad id with spaces" and len(generated) == 32


def test_error_body_contains_request_id(client):
    resp = client.get("/users/u1/values")            # 401, no token
    assert resp.status_code == 401
    assert body(resp)["request_id"] == resp.headers["X-Request-ID"]


def test_unhandled_error_logged_with_request_id_and_redacted(client, headers, captured):
    from unittest import mock
    with mock.patch("controller.value_controller.get_db", side_effect=RuntimeError("db at me@example.com password=x1")):
        resp = client.get("/users/u1/values", headers=headers)
    assert resp.status_code == 500
    errors = [e for e in captured() if e["level"] == "ERROR"]
    assert errors and errors[0]["request_id"] == body(resp)["request_id"]
    dumped = json.dumps(errors)
    assert "me@example.com" not in dumped and "x1" not in dumped
    assert "Traceback" in errors[0]["exc"]


def test_no_emails_or_tokens_in_test_logs(client, db, captured):
    from conftest import insert_user
    insert_user(db, email="login@example.com", password="secret123")
    client.post("/auth/login", json={"email": "login@example.com", "password": "secret123"})
    client.post("/auth/login", json={"email": "login@example.com", "password": "wrong-pass"})
    dumped = json.dumps(captured())
    assert "login@example.com" not in dumped
    assert "secret123" not in dumped and "eyJ" not in dumped


def test_configure_logging_replaces_its_own_handler():
    root = logging.getLogger()
    before = [h for h in root.handlers if getattr(h, "_coresync", False)]
    logging_setup.configure_logging("text")
    logging_setup.configure_logging("json")
    ours = [h for h in root.handlers if getattr(h, "_coresync", False)]
    assert len(ours) == 1 and isinstance(ours[0].formatter, JsonFormatter)
    assert len(before) <= 1


def test_text_format_has_request_id_placeholder():
    record = logging.LogRecord("x", logging.INFO, __file__, 1, "hello", None, None)
    assert "[-] hello" in logging_setup._TextFormatter(logging_setup.TEXT_FORMAT).format(record)
