"""Spam-complaint (ARF / FBL) handling (I-11.11)."""
import pytest

from email_delivery import bounces, complaints, unsubscribe
from email_delivery.outbox import send_email_later
from jobs import bounces as bounce_job
from test_bounces import FakeImap, _tampered


def arf(mail_from="bounces@coresync.me", rcpt="ann@example.com", feedback="abuse", return_path=None):
    original_rp = f"Return-Path: <{return_path}>\n" if return_path else ""
    return f"""From: staff@hotmail.com
To: fbl@coresync.me
Subject: complaint about message from 1.2.3.4
MIME-Version: 1.0
Content-Type: multipart/report; report-type=feedback-report; boundary="B"

--B
Content-Type: text/plain

This is an email abuse report.

--B
Content-Type: message/feedback-report

Feedback-Type: {feedback}
User-Agent: SomeGenerator/1.0
Version: 1
Original-Mail-From: <{mail_from}>
Original-Rcpt-To: <{rcpt}>

--B
Content-Type: message/rfc822

{original_rp}From: CoreSync <no-reply@coresync.me>
To: {rcpt}
Subject: Your weekly digest

Hello
--B--
""".encode()


@pytest.fixture
def ann(db, user):
    db.users.update_one({"_id": "u1"}, {"$set": {"email": "ann@example.com", "subscribed_to_news": True}})


def test_complained_users_receive_only_transactional_mail(app, db, ann, outbox):
    with app.app_context():
        assert complaints.process_message(db, arf(mail_from=bounces.verp_address("u1"))) == ["complained"]
        user = db.users.find_one({"_id": "u1"})
        assert user["email_complained_at"] and user["subscribed_to_news"] is False
        assert all(user["email_preferences"][c] is False for c in unsubscribe.UNSUBSCRIBABLE)
        assert not unsubscribe.wants(user, "digest") and unsubscribe.wants(user, "security")
        consent = db.consents.find_one({"user_id": "u1", "kind": "marketing"}, sort=[("at", -1)])
        assert consent["granted"] is False and consent["source"] == "complaint"
        send_email_later("verify_email", "ann@example.com", "en", {"name": "Ann", "link": "x"}, category="digest")
        assert outbox == []
        send_email_later("verify_email", "ann@example.com", "en", {"name": "Ann", "link": "x"})   # transactional
        assert len(outbox) == 1


def test_user_found_by_return_path_or_recipient(app, db, ann):
    with app.app_context():
        found = complaints.parse_arf(arf(return_path=bounces.verp_address("u1")))
        assert found == [{"user_id": "u1", "recipient": "ann@example.com", "feedback_type": "abuse"}]
        assert complaints.process_message(db, arf(return_path=bounces.verp_address("u1"))) == ["complained"]
        assert complaints.process_message(db, arf(mail_from=bounces.verp_address("gone"))) == ["unknown_user"]
        assert complaints.process_message(db, arf(feedback="not-spam")) == ["ignored"]
        assert complaints.parse_arf(b"From: a@b.c\n\nhello") == []


def test_the_bounce_mailbox_job_handles_complaints_too(app, db, ann, monkeypatch):
    with app.app_context():
        imap = FakeImap([arf(mail_from=bounces.verp_address("u1"))])
        monkeypatch.setattr(bounce_job, "connect", lambda config: imap)
        assert bounce_job.read_bounce_mailbox.fn() == ["complained"]
        assert imap.deleted == {1}


def test_unsigned_complaints_never_unsubscribe_a_user(app, db, ann):
    """B-020: an ARF report without our VERP signature is ignored, whatever recipient it names."""
    with app.app_context():
        assert complaints.process_message(db, arf()) == ["unsigned"]
        tampered = _tampered(bounces.verp_address("u1"))
        assert complaints.process_message(db, arf(mail_from=tampered)) == ["unsigned"]
        user = db.users.find_one({"_id": "u1"})
        assert user["subscribed_to_news"] is True and "email_complained_at" not in user
        assert not user.get("email_preferences")
