"""Email sending adapter (plans/11 I-11.01)."""
import json
import os
import smtplib
import urllib.request
import uuid
from unittest import mock

import pytest

from email_delivery import (ConsoleBackend, EmailMessage, MemoryBackend, SmtpBackend, get_email_sender,
                            set_email_sender)
from email_delivery.sender import build_sender

MSG = EmailMessage(to="ada@example.com", subject="Hello", text="Plain body", html="<p>HTML body</p>",
                   headers={"X-Test": "1"})


def test_memory_backend_builds_multipart_mime():
    sender = MemoryBackend("CoreSync <no-reply@coresync.me>")
    message_id = sender.send_message(MSG)
    mime = sender.outbox[0]
    assert mime["To"] == "ada@example.com" and mime["Subject"] == "Hello"
    assert mime["From"] == "CoreSync <no-reply@coresync.me>"
    assert mime["X-Test"] == "1" and mime["Message-ID"] == message_id
    assert message_id.endswith("@coresync.me>")
    assert mime.get_body(("plain",)).get_content().strip() == "Plain body"
    assert "HTML body" in mime.get_body(("html",)).get_content()


def test_text_only_message():
    sender = MemoryBackend("a@b.c")
    sender.send_message(EmailMessage(to="x@y.z", subject="s", text="t"))
    assert not sender.outbox[0].is_multipart()


def test_console_backend_logs(caplog):
    import logging
    with caplog.at_level(logging.INFO):
        ConsoleBackend("a@b.c").send_message(MSG)
    assert "Plain body" in caplog.text


@pytest.mark.parametrize("security, cls", [("none", "SMTP"), ("starttls", "SMTP"), ("ssl", "SMTP_SSL")])
def test_smtp_backend_connection_modes(security, cls):
    smtp = mock.MagicMock()
    with mock.patch.object(smtplib, cls, return_value=smtp) as connect:
        SmtpBackend("a@b.c", "mail.local", 2525, "user", "pw", security).send_message(MSG)
    connect.assert_called_once()
    conn = smtp.__enter__.return_value
    assert smtp.starttls.called is (security == "starttls")
    conn.login.assert_called_once_with("user", "pw")
    conn.send_message.assert_called_once()


def test_smtp_without_credentials_skips_login():
    smtp = mock.MagicMock()
    with mock.patch.object(smtplib, "SMTP", return_value=smtp):
        SmtpBackend("a@b.c", "mail.local", 1025, security="none").send_message(MSG)
    smtp.__enter__.return_value.login.assert_not_called()


@pytest.mark.parametrize("config, expected", [
    ({"email_backend": "memory"}, MemoryBackend),
    ({"email_backend": "console"}, ConsoleBackend),
    ({"dev_mode": True}, ConsoleBackend),
    ({"smtp_host": "mailpit", "smtp_port": "1025", "smtp_security": "none"}, SmtpBackend),
])
def test_build_sender(config, expected):
    assert isinstance(build_sender(config), expected)


@pytest.mark.parametrize("config", [{"email_backend": "carrier-pigeon"}, {"email_backend": "smtp"}, {}])
def test_build_sender_rejects_bad_config(config):
    with pytest.raises(ValueError):
        build_sender(config)


def test_get_and_set_sender_per_app(app):
    memory = MemoryBackend("a@b.c")
    set_email_sender(app, memory)
    try:
        assert get_email_sender(app) is memory
    finally:
        app.extensions.pop("coresync_email_sender", None)


MAILPIT = os.environ.get("MAILPIT_URL")   # e.g. http://localhost:8025 with `docker compose up mailpit`


@pytest.mark.skipif(not MAILPIT, reason="set MAILPIT_URL (and SMTP_HOST/SMTP_PORT) to run against Mailpit")
def test_send_through_mailpit():
    subject = f"Integration {uuid.uuid4().hex[:8]}"
    host = os.environ.get("SMTP_HOST", "localhost")
    port = int(os.environ.get("SMTP_PORT", "1025"))
    SmtpBackend("CoreSync <no-reply@coresync.me>", host, port, security="none").send_message(
        EmailMessage(to="ada@example.com", subject=subject, text="hi", html="<b>hi</b>"))
    with urllib.request.urlopen(f"{MAILPIT}/api/v1/search?query=subject:%22{subject.replace(' ', '%20')}%22") as resp:
        found = json.load(resp)
    assert found["messages_count"] == 1
