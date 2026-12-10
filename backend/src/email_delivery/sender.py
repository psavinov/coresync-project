"""Email sending adapter (plans/11 I-11.01).

Code sends mail through one interface, `get_email_sender().send_message(msg)`
(and, once templates exist, `.send(template, to, lang, params)`, I-11.02).
The backend is configuration only:

| EMAIL_BACKEND | Use |
|---------------|-----|
| `smtp`    | any SMTP server: Mailpit locally (`SMTP_HOST=mailpit SMTP_PORT=1025`), our Postfix in production |
| `console` | logs the message (default in dev mode when no SMTP_HOST is set) |
| `memory`  | keeps messages in `.outbox` (tests) |

The package is called `email_delivery` because `email` is the stdlib module.
"""
import email.message
import email.utils
import logging
import smtplib
import ssl
import time
from dataclasses import dataclass, field

import metrics

from flask import current_app

log = logging.getLogger(__name__)

EXTENSION_KEY = "coresync_email_sender"


@dataclass
class EmailMessage:
    to: str
    subject: str
    text: str
    html: str | None = None
    headers: dict = field(default_factory=dict)
    sender: str | None = None       # defaults to the configured EMAIL_FROM
    category: str = "transactional"
    return_path: str | None = None  # envelope sender (VERP bounce address, I-11.10)

    def to_mime(self, default_sender):
        mime = email.message.EmailMessage()
        mime["From"] = self.sender or default_sender
        mime["To"] = self.to
        mime["Subject"] = self.subject
        mime["Date"] = email.utils.formatdate(localtime=False)
        mime["Message-ID"] = email.utils.make_msgid(domain=default_sender.rsplit("@", 1)[-1].strip(">"))
        for name, value in self.headers.items():
            del mime[name]          # a caller's Message-ID (support threading, I-11.13) replaces the generated one
            mime[name] = value
        mime.set_content(self.text)
        if self.html:
            mime.add_alternative(self.html, subtype="html")
        return mime


class EmailSender:
    def __init__(self, default_sender):
        self.default_sender = default_sender

    def send_message(self, message):
        mime = message.to_mime(self.default_sender)
        started = time.monotonic()
        self._deliver(mime, message)
        metrics.observe("email_send_duration_seconds", time.monotonic() - started)      # OB-06
        return mime["Message-ID"]

    def send(self, template, to, lang="en", params=None, return_path=None, **kwargs):
        from email_delivery.templates import render   # I-11.02
        message = render(template, to, lang, params or {}, **kwargs)
        message.return_path = return_path
        return self.send_message(message)

    def _deliver(self, mime, message):  # pragma: no cover - abstract
        raise NotImplementedError


class SmtpBackend(EmailSender):
    def __init__(self, default_sender, host, port=587, username=None, password=None,
                 security="starttls", timeout=10):
        super().__init__(default_sender)
        self.host, self.port = host, int(port)
        self.username, self.password = username, password
        self.security = security           # starttls | ssl | none
        self.timeout = timeout

    def _connect(self):
        if self.security == "ssl":
            return smtplib.SMTP_SSL(self.host, self.port, timeout=self.timeout,
                                    context=ssl.create_default_context())
        smtp = smtplib.SMTP(self.host, self.port, timeout=self.timeout)
        if self.security == "starttls":
            smtp.starttls(context=ssl.create_default_context())
        return smtp

    def _deliver(self, mime, message):
        with self._connect() as smtp:
            if self.username:
                smtp.login(self.username, self.password or "")
            smtp.send_message(mime, from_addr=message.return_path)
        log.info("Email sent: category=%s subject=%r", message.category, message.subject)


class ConsoleBackend(EmailSender):
    def _deliver(self, mime, message):
        log.info("Email (console backend) to=%s subject=%r\n%s", message.to, message.subject, message.text)


class MemoryBackend(EmailSender):
    def __init__(self, default_sender):
        super().__init__(default_sender)
        self.outbox = []

    def _deliver(self, mime, message):
        mime.envelope_from = message.return_path
        self.outbox.append(mime)


def build_sender(config):
    sender = config.get("email_from") or "CoreSync <no-reply@coresync.me>"
    backend = config.get("email_backend")
    if not backend:
        backend = "smtp" if config.get("smtp_host") else ("console" if config.get("dev_mode") else "smtp")
    if backend == "console":
        return ConsoleBackend(sender)
    if backend == "memory":
        return MemoryBackend(sender)
    if backend != "smtp":
        raise ValueError(f"Unknown EMAIL_BACKEND {backend!r}")
    if not config.get("smtp_host"):
        raise ValueError("SMTP_HOST is required for EMAIL_BACKEND=smtp")
    return SmtpBackend(sender, config["smtp_host"], config.get("smtp_port") or 587,
                       config.get("smtp_username"), config.get("smtp_password"),
                       (config.get("smtp_security") or "starttls").lower())


def get_email_sender(app=None):
    app = app or current_app._get_current_object()
    sender = app.extensions.get(EXTENSION_KEY)
    if sender is None:
        sender = app.extensions[EXTENSION_KEY] = build_sender(app.config)
    return sender


def set_email_sender(app, sender):
    app.extensions[EXTENSION_KEY] = sender
