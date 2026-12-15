"""Bounce handling: VERP + DSN parsing (I-11.10)."""
import pytest

from email_delivery import bounces
from email_delivery.outbox import send_email_later
from helpers import body
from jobs import bounces as bounce_job


def dsn(verp, recipient="ann@example.com", action="failed", status="5.1.1",
        diagnostic="smtp; 550 5.1.1 <ann@example.com>: Recipient address rejected: User unknown"):
    return f"""From: MAILER-DAEMON@mx.example.com (Mail Delivery System)
To: {verp}
Subject: Undelivered Mail Returned to Sender
MIME-Version: 1.0
Content-Type: multipart/report; report-type=delivery-status; boundary="B"

--B
Content-Type: text/plain

This is the mail system at host mx.example.com. I'm sorry to have to inform you that your message could not be delivered.

--B
Content-Type: message/delivery-status

Reporting-MTA: dns; mx.example.com
Arrival-Date: Wed,  1 May 2024 12:00:00 +0000

Final-Recipient: rfc822; {recipient}
Original-Recipient: rfc822;{recipient}
Action: {action}
Status: {status}
Diagnostic-Code: {diagnostic}

--B
Content-Type: text/rfc822-headers

From: CoreSync <no-reply@coresync.me>
To: {recipient}
Subject: Your weekly digest

--B--
""".encode()


@pytest.fixture
def ann(db, user):
    db.users.update_one({"_id": "u1"}, {"$set": {"email": "ann@example.com"}})
    return "u1"


def test_verp_round_trip_and_tampering(app):
    with app.app_context():
        addr = bounces.verp_address("u1")
        assert addr.startswith("bounce+u1.") and len(addr.split("@")[0]) <= 64
        assert bounces.user_from_verp(f"Bounces <{addr}>") == "u1"
        forged = addr.replace("bounce+u1.", "bounce+u2.")
        assert bounces.user_from_verp(forged) is None and bounces.user_from_verp("someone@else.com") is None


def test_parse_hard_and_soft_dsns(app):
    with app.app_context():
        verp = bounces.verp_address("u1")
        hard = bounces.parse_dsn(dsn(verp))
        assert hard == [{"user_id": "u1", "recipient": "ann@example.com", "action": "failed", "status": "5.1.1",
                         "diagnostic": "smtp; 550 5.1.1 <ann@example.com>: Recipient address rejected: User unknown",
                         "hard": True}]
        soft = bounces.parse_dsn(dsn(verp, action="delayed", status="4.2.2", diagnostic="smtp; 452 mailbox full"))
        assert soft[0]["hard"] is False and soft[0]["status"] == "4.2.2"
        assert bounces.parse_dsn(b"From: a@b.c\nSubject: hi\n\nnot a report") == []


def test_hard_bounce_stops_further_sends(app, db, ann, outbox):
    with app.app_context():
        send_email_later("verify_email", "ann@example.com", "en", {"name": "Ann", "link": "https://x"})
        assert len(outbox) == 1 and outbox[0].envelope_from == bounces.verp_address("u1")
        assert bounces.process_message(db, dsn(bounces.verp_address("u1"))) == ["hard"]
        user = db.users.find_one({"_id": "u1"})
        assert user["email_status"] == "undeliverable" and user["last_bounce"]["status"] == "5.1.1"
        send_email_later("verify_email", "ann@example.com", "en", {"name": "Ann", "link": "https://x"})
        assert len(outbox) == 1                                   # nothing more goes out
        send_email_later("verify_email", "stranger@example.com", "en", {"name": "S", "link": "https://x"})
        assert len(outbox) == 2 and outbox[1].envelope_from is None   # unknown address: no VERP


def test_soft_bounces_add_up_and_unknown_users(app, db, ann):
    with app.app_context():
        verp = bounces.verp_address("u1")
        soft = dsn(verp, action="delayed", status="4.2.2", diagnostic="smtp; 452 full")
        for _ in range(bounces.SOFT_BOUNCE_LIMIT - 1):
            assert bounces.process_message(db, soft) == ["soft"]
        assert db.users.find_one({"_id": "u1"}).get("email_status") is None
        bounces.process_message(db, soft)
        assert db.users.find_one({"_id": "u1"})["email_status"] == "undeliverable"
        # A valid signature for a user that no longer exists changes nothing.
        assert bounces.process_message(db, dsn(bounces.verp_address("gone"))) == ["unknown_user"]
        assert bounces.process_message(db, dsn(verp, action="delivered", status="2.0.0")) == ["ignored"]


def test_changing_the_email_makes_it_deliverable_again(client, db, ann, headers, outbox):
    """B-018: the new address takes over (deliverable, banner off) once its confirmation link is used."""
    from test_email_change import link_token
    db.users.update_one({"_id": "u1"}, {"$set": {"email_status": "undeliverable", "soft_bounces": 3}})
    resp = client.patch("/users/u1", headers=headers, json={"email": "ann.new@example.com"})
    assert resp.status_code == 200, body(resp)
    assert body(resp)["pending_email"] == "ann.new@example.com" and body(resp)["email_status"] == "undeliverable"
    token = link_token(outbox, "ann.new@example.com", "confirm-email")
    assert client.post("/auth/email-change/confirm", json={"token": token}).status_code == 200
    user = db.users.find_one({"_id": "u1"})
    assert user["email"] == "ann.new@example.com" and user["soft_bounces"] == 0 and "email_status" not in user
    assert not bounces.is_undeliverable(user)


class FakeImap:
    def __init__(self, messages):
        self.messages = dict(enumerate(messages, 1))
        self.deleted, self.expunged, self.logged_out = set(), False, False

    def select(self, box):
        return "OK", [b"1"]

    def search(self, charset, criterion):
        return "OK", [b" ".join(str(n).encode() for n in self.messages)]

    def fetch(self, num, what):
        return "OK", [(b"1 (RFC822 {n}", self.messages[int(num)]), b")"]

    def store(self, num, flags, value):
        self.deleted.add(int(num))

    def expunge(self):
        self.expunged = True

    def logout(self):
        self.logged_out = True


def test_mailbox_job_processes_and_deletes_reports(app, db, ann, monkeypatch):
    with app.app_context():
        imap = FakeImap([dsn(bounces.verp_address("u1")), b"From: a@b.c\n\nnot a dsn"])
        assert bounces.read_mailbox(db, imap) == ["hard"]
        assert imap.deleted == {1, 2} and imap.expunged
        assert bounce_job.connect({}) is None
        second = FakeImap([dsn(bounces.verp_address("u1"))])
        monkeypatch.setattr(bounce_job, "connect", lambda config: second)
        assert bounce_job.read_bounce_mailbox.fn() == ["hard"] and second.logged_out


def test_job_is_a_no_op_without_a_mailbox(app):
    with app.app_context():
        assert bounce_job.read_bounce_mailbox.fn() == []


def test_banner_flag_stays_until_the_new_address_is_verified(client, db, ann, headers, outbox):
    """I-11.12: user JSON carries `email_status`; a change after a bounce keeps it until confirmed (B-018)."""
    from test_email_change import link_token
    db.users.update_one({"_id": "u1"}, {"$set": {"email_status": "undeliverable"}})
    resp = body(client.patch("/users/u1", headers=headers, json={"name": "Ann"}))
    assert resp["email_status"] == "undeliverable"
    resp = body(client.patch("/users/u1", headers=headers, json={"email": "ann.fixed@example.com"}))
    assert resp["email_status"] == "undeliverable" and resp["pending_email"] == "ann.fixed@example.com"
    token = link_token(outbox, "ann.fixed@example.com", "confirm-email")
    assert client.post("/auth/email-change/confirm", json={"token": token}).status_code == 200
    assert "email_status" not in db.users.find_one({"_id": "u1"})
    assert body(client.patch("/users/u1", headers=headers, json={"name": "Ann B"}))["email_status"] is None


def _tampered(address):
    local, domain = address.split("@")
    return local[:-1] + ("0" if local[-1] != "0" else "1") + "@" + domain


def test_unsigned_or_tampered_bounces_never_flag_a_user(app, db, ann):
    """B-020: a hand-written DSN naming a user's address must not stop their email."""
    with app.app_context():
        forged = [dsn("bounces@coresync.me"),                                  # no VERP at all
                  dsn(_tampered(bounces.verp_address("u1"))),                     # tampered signature
                  dsn(bounces.verp_address("u1").replace("u1", "u2", 1))]        # signature for another id
        for raw in forged:
            assert bounces.process_message(db, raw) == ["unsigned"]
        for _ in range(bounces.SOFT_BOUNCE_LIMIT + 1):
            bounces.process_message(db, dsn("bounces@coresync.me", action="delayed", status="4.2.2"))
        user = db.users.find_one({"_id": "u1"})
        assert user.get("email_status") is None and not user.get("soft_bounces") and "last_bounce" not in user


def test_imap_over_ssl_verifies_the_server_certificate(monkeypatch):
    """SF-022: the bounce/support mailbox login must not go to a server with an unverified certificate."""
    import ssl
    seen = {}

    class FakeSSL:
        def __init__(self, host, port, ssl_context=None, timeout=None):
            seen.update(host=host, port=port, context=ssl_context, timeout=timeout)

        def login(self, user, password):
            seen["login"] = user

    monkeypatch.setattr(bounce_job.imaplib, "IMAP4_SSL", FakeSSL)
    bounce_job.connect({"bounce_imap_host": "imap.example.com", "bounce_imap_ssl": True, "bounce_imap_user": "b"})
    ctx = seen["context"]
    assert seen["port"] == 993 and seen["login"] == "b"
    assert seen["timeout"] == bounce_job.IMAP_TIMEOUT_SECONDS          # BR-02: never waits forever
    assert ctx is not None and ctx.verify_mode == ssl.CERT_REQUIRED and ctx.check_hostname
