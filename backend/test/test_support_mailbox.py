"""Inbound support mailbox → tickets (I-11.13): new tickets, threading by Message-ID / [#ref], loops and duplicates."""
from email.message import EmailMessage

import pytest

from conftest import insert_user, make_admin
from jobs import support_mailbox as mailbox_job
from support import inbound
from support.service import COLLECTION
from test_bounces import FakeImap

API = "/api/v1/admin/tickets"


def mail(sender="Carol <carol@example.com>", subject="Can't log in", body="Help, the code never arrives.",
         message_id="<m1@mail.example.com>", in_reply_to=None, html=None, headers=None, attachment=False):
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = sender, "support@coresync.me", subject
    if message_id:
        msg["Message-ID"] = message_id
    if in_reply_to:
        msg["In-Reply-To"] = in_reply_to
        msg["References"] = in_reply_to
    for name, value in (headers or {}).items():
        msg[name] = value
    if body is not None:
        msg.set_content(body)
    if html:
        if body is None:
            msg.set_content(html, subtype="html")
        else:
            msg.add_alternative(html, subtype="html")
    if attachment:
        msg.add_attachment(b"\x89PNG....", maintype="image", subtype="png", filename="shot.png")
    return msg.as_bytes()


@pytest.fixture
def ctx(app):
    with app.test_request_context("/"):
        yield


def tickets(db):
    return list(db[COLLECTION].find().sort("created_at", 1))


def test_new_mail_opens_a_ticket_linked_to_the_account(db, ctx):
    insert_user(db, user_id="c1", email="carol@example.com", name="Carol")
    assert inbound.process_message(db, mail(attachment=True)) == "created"
    [ticket] = tickets(db)
    assert (ticket["source"], ticket["type"], ticket["status"], ticket["user_id"]) == ("email", "support", "open", "c1")
    assert ticket["subject"] == "Can't log in" and ticket["name"] == "Carol"
    message = ticket["messages"][0]
    assert message["message_id"] == "<m1@mail.example.com>"
    assert message["body"].startswith("Help, the code never arrives.") and "1 attachment(s) not kept" in message["body"]


def test_reply_to_a_staff_answer_appends_to_the_same_ticket(client, db, ctx, outbox):
    admin = make_admin(db)
    inbound.process_message(db, mail())
    [ticket] = tickets(db)
    assert client.post(f"{API}/{ticket['_id']}/replies", headers=admin, json={"body": "Try again now."}
                       ).status_code == 201
    [sent] = outbox
    assert sent["Message-ID"].startswith(f"<support.{ticket['_id']}.") and sent["In-Reply-To"] == "<m1@mail.example.com>"
    assert tickets(db)[0]["messages"][1]["message_id"] == sent["Message-ID"]

    # The user's mail client answers: In-Reply-To names our reply, the quote is cut off, the ticket reopens.
    answer = mail(subject=f"Re: Can't log in [#{ticket['ref']}]", message_id="<m2@mail.example.com>",
                  in_reply_to=sent["Message-ID"],
                  body="Works now, thanks!\n\nOn Mon, 1 Dec 2026 at 10:00, CoreSync wrote:\n> Try again now.\n")
    assert inbound.process_message(db, answer) == "appended"
    [ticket] = tickets(db)
    assert ticket["status"] == "open" and [m["from"] for m in ticket["messages"]] == ["user", "staff", "user"]
    assert ticket["messages"][2]["body"] == "Works now, thanks!"

    # The next staff reply answers the latest email of the thread.
    outbox.clear()
    client.post(f"{API}/{ticket['_id']}/replies", headers=admin, json={"body": "Great."})
    assert outbox[0]["In-Reply-To"] == "<m2@mail.example.com>"
    assert "<m1@mail.example.com>" in outbox[0]["References"]


def test_subject_reference_threads_when_headers_are_missing(db, ctx):
    inbound.process_message(db, mail())
    ref = tickets(db)[0]["ref"]
    follow_up = mail(subject=f"Re: Can't log in [#{ref}]", message_id="<m3@x>", body="Any news?")
    assert inbound.process_message(db, follow_up) == "appended"
    # An earlier email of the user threads too (they answer their own mail).
    assert inbound.process_message(db, mail(subject="also", message_id="<m4@x>", in_reply_to="<m3@x>")) == "appended"
    assert len(tickets(db)) == 1 and len(tickets(db)[0]["messages"]) == 3


def test_someone_else_cannot_write_into_a_ticket(db, ctx):
    inbound.process_message(db, mail())
    ticket = tickets(db)[0]
    other = mail(sender="mallory@example.com", subject=f"Re: [#{ticket['ref']}]", message_id="<e1@x>",
                 in_reply_to="<m1@mail.example.com>")
    assert inbound.process_message(db, other) == "created"
    assert len(tickets(db)[0]["messages"]) == 1
    assert tickets(db)[1]["email"] == "mallory@example.com" and tickets(db)[1]["subject"] == "Re:"


def test_closed_ticket_is_not_reopened(db, ctx):
    inbound.process_message(db, mail())
    db[COLLECTION].update_one({}, {"$set": {"status": "closed"}})
    assert inbound.process_message(db, mail(message_id="<m9@x>", in_reply_to="<m1@mail.example.com>")) == "created"
    assert [t["status"] for t in tickets(db)] == ["closed", "open"]


@pytest.mark.parametrize("kwargs", [
    {"headers": {"Auto-Submitted": "auto-replied"}},
    {"headers": {"Precedence": "bulk"}},
    {"headers": {"X-Autoreply": "yes"}},
    {"sender": "MAILER-DAEMON@mx.example.com"},
    {"sender": "CoreSync <support@coresync.me>"},
])
def test_automated_and_own_mail_is_ignored(db, ctx, kwargs):
    assert inbound.process_message(db, mail(**kwargs)) == "ignored"
    assert tickets(db) == []


def test_duplicate_message_id_is_filed_once(db, ctx):
    assert inbound.process_message(db, mail()) == "created"
    assert inbound.process_message(db, mail()) == "duplicate"
    assert len(tickets(db)) == 1


def test_html_only_mail_and_reply_to(db, ctx):
    raw = mail(body=None, html="<p>Hello<br>team</p><script>x()</script><p>Tom &amp; Jerry</p>",
               headers={"Reply-To": "Carol Work <carol@work.example.com>"})
    assert inbound.process_message(db, raw) == "created"
    ticket = tickets(db)[0]
    assert ticket["email"] == "carol@work.example.com"
    assert ticket["messages"][0]["body"] == "Hello\nteam\nTom & Jerry"


def test_strip_quoted_keeps_text_without_a_quote():
    assert inbound.strip_quoted("Line one\n\n\n\nLine two\n> quoted") == "Line one\n\nLine two"
    assert inbound.strip_quoted("> only a quote") == "> only a quote"


def test_mailbox_job_files_and_deletes(app, db, monkeypatch):
    with app.app_context():
        imap = FakeImap([mail(), mail(message_id="<m2@x>", headers={"Auto-Submitted": "auto-replied"})])
        assert inbound.read_mailbox(db, imap) == ["created", "ignored"]
        assert imap.deleted == {1, 2} and imap.expunged
        assert mailbox_job.read_support_mailbox.fn() == []                  # no SUPPORT_IMAP_HOST: off
        second = FakeImap([mail(message_id="<m3@x>")])
        monkeypatch.setattr(mailbox_job, "connect", lambda config, prefix: second)
        assert mailbox_job.read_support_mailbox.fn() == ["created"] and second.logged_out


def test_a_broken_message_does_not_block_the_rest(app, db, monkeypatch):
    calls = []

    def flaky(db_, raw, now=None):
        calls.append(raw)
        if len(calls) == 1:
            raise RuntimeError("boom")
        return "created"

    monkeypatch.setattr(inbound, "process_message", flaky)
    imap = FakeImap([b"x", b"y"])
    assert inbound.read_mailbox(db, imap) == ["created"] and imap.deleted == {2}
