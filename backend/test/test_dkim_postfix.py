"""Our Postfix + OpenDKIM container signs outgoing mail (plans/11 I-11.14).

Integration test: runs only when scripts/check_dkim.sh (or you) start the `postfix` compose profile and set
POSTFIX_SMTP (host:port), MAILPIT_URL and DKIM_PUBLIC_KEY_FILE (the `<selector>.txt` record from the container).
The message goes through the app's own SMTP backend, Postfix signs it and relays it to Mailpit; the raw message from
Mailpit must verify against the test public key, and fail once tampered with.
"""
import json
import os
import re
import urllib.request
import uuid

import pytest

POSTFIX = os.environ.get("POSTFIX_SMTP")
MAILPIT = os.environ.get("MAILPIT_URL")
KEY_FILE = os.environ.get("DKIM_PUBLIC_KEY_FILE")
DOMAIN = os.environ.get("MAIL_DOMAIN", "coresync.me")
SELECTOR = os.environ.get("DKIM_SELECTOR", "local")

pytestmark = pytest.mark.skipif(not (POSTFIX and MAILPIT and KEY_FILE),
                                reason="run scripts/check_dkim.sh (needs the postfix compose profile)")


def txt_record(path):
    """The TXT value from opendkim-genkey's zone-file snippet: the quoted parts joined."""
    return "".join(re.findall(r'"([^"]*)"', open(path).read())).encode()


def fetch_raw(subject):
    query = urllib.parse.quote(f'subject:"{subject}"')
    for _ in range(20):
        with urllib.request.urlopen(f"{MAILPIT}/api/v1/search?query={query}") as resp:
            found = json.load(resp)
        if found["messages_count"]:
            with urllib.request.urlopen(f"{MAILPIT}/api/v1/message/{found['messages'][0]['ID']}/raw") as resp:
                return resp.read()
        import time
        time.sleep(0.5)
    raise AssertionError(f"{subject!r} never reached Mailpit")


def test_mail_through_postfix_is_dkim_signed():
    import dkim

    from email_delivery.sender import EmailMessage, SmtpBackend

    subject = f"DKIM check {uuid.uuid4().hex[:8]}"
    host, port = POSTFIX.rsplit(":", 1)
    SmtpBackend(f"CoreSync <no-reply@{DOMAIN}>", host, int(port), security="none").send_message(
        EmailMessage(to="ada@example.com", subject=subject, text="Hi Ada", html="<p>Hi Ada</p>",
                     headers={"List-Unsubscribe": "<https://coresync.me/u/x>"}))
    raw = fetch_raw(subject)

    assert b"DKIM-Signature:" in raw
    signature = re.search(rb"DKIM-Signature:(.*?)\r?\n(?=\S)", raw, re.S).group(1)
    assert re.search(rb"\bd=" + DOMAIN.encode() + rb";", signature) and re.search(rb"\bs=" + SELECTOR.encode() + rb";", signature)
    assert b"list-unsubscribe" in signature.lower()            # Gmail/Yahoo bulk-sender header is covered

    record = txt_record(KEY_FILE)
    dns = lambda name, timeout=5: record if name == f"{SELECTOR}._domainkey.{DOMAIN}.".encode() else b""  # noqa: E731
    assert dkim.verify(raw, dnsfunc=dns)
    assert not dkim.verify(raw.replace(b"Hi Ada", b"Hi Eve"), dnsfunc=dns)
