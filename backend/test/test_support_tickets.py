"""Support tickets (I-14.11): model, admin API (list, status, assignee, reply by email), audited lookups."""
import io
import re
from pathlib import Path

import pytest
from PIL import Image

from conftest import auth, insert_user, make_admin
from rbac.assignments import grant
from support import service
from support.controller import MAX_REQUEST
from support.service import COLLECTION, SCREENSHOT_PIXELS, InvalidScreenshot, create_ticket, decode_screenshot

API = "/api/v1/admin/tickets"


@pytest.fixture
def admin(db):
    return make_admin(db)


@pytest.fixture
def ticket(db, app):
    insert_user(db, user_id="c1", email="carol@example.com", name="Carol", language="es")
    with app.test_request_context("/"):
        return create_ticket(db, email=" Carol@Example.com ", subject="Can't add a goal", body="It spins forever.",
                             type="bug", context={"route": "/app/values", "locale": "es", "secret": "dropped"})


def test_create_links_the_account_and_keeps_only_safe_context(db, ticket):
    assert ticket["user_id"] == "c1" and ticket["email"] == "carol@example.com" and ticket["name"] == "Carol"
    assert ticket["context"] == {"route": "/app/values", "locale": "es"} and ticket["status"] == "open"
    assert ticket["ref"].startswith("T") and len(ticket["ref"]) == 6
    assert ticket["messages"][0]["from"] == "user"
    with pytest.raises(ValueError):
        create_ticket(db, email="x@example.com", subject="s", body="b", type="spam")


def test_list_filters_and_audited_lookups(client, db, admin, ticket):
    create_ticket(db, email="dave@example.com", subject="Idea", body="Dark mode please", type="feature")
    items = client.get(API, headers=admin).get_json()["items"]
    assert len(items) == 2 and all("messages" not in t for t in items)
    assert [t["type"] for t in client.get(f"{API}?type=bug", headers=admin).get_json()["items"]] == ["bug"]
    assert client.get(f"{API}?status=nope", headers=admin).status_code == 400
    assert db.audit_log.count_documents({"action": "ticket.lookup"}) == 0      # browsing isn't a person lookup
    found = client.get(f"{API}?email=CAROL@example.com", headers=admin).get_json()["items"]
    assert [t["_id"] for t in found] == [ticket["_id"]]
    lookup = db.audit_log.find_one({"action": "ticket.lookup"})
    assert lookup["target_id"] == "carol@example.com" and lookup["after"]["results"] == 1
    detail = client.get(f"{API}/{ticket['_id']}", headers=admin).get_json()
    assert detail["messages"][0]["body"] == "It spins forever."
    view = db.audit_log.find_one({"action": "ticket.view"})
    assert view["target_id"] == ticket["_id"] and "It spins" not in str(view)
    assert client.get(f"{API}/nope", headers=admin).status_code == 404


def test_status_and_assignee(client, db, admin, ticket):
    url = f"{API}/{ticket['_id']}"
    insert_user(db, user_id="m1", email="m1@example.com", email_verified=True)
    grant(db, "m1", "moderator", granted_by="t")
    assert client.patch(url, headers=admin, json={"assignee": "c1"}).get_json()["fields"][0]["rule"] == "staff"
    assert client.patch(url, headers=admin, json={"status": "lost"}).status_code == 400
    assert client.patch(url, headers=admin, json={"x": 1}).status_code == 400
    res = client.patch(url, headers=admin, json={"assignee": "m1", "status": "resolved"}).get_json()
    assert (res["assignee"], res["status"]) == ("m1", "resolved")
    assert [t["_id"] for t in client.get(f"{API}?assignee=m1", headers=admin).get_json()["items"]] == [ticket["_id"]]
    entry = db.audit_log.find_one({"action": "ticket.update"})
    assert entry["before"] == {"status": "open", "assignee": None} and entry["after"]["assignee"] == "m1"
    assert client.patch(url, headers=admin, json={"assignee": None}).get_json()["assignee"] is None


def test_reply_is_emailed_with_reply_to_and_recorded(client, db, admin, ticket, outbox):
    res = client.post(f"{API}/{ticket['_id']}/replies", headers=admin, json={"body": "Fixed today.\nThanks!"})
    assert res.status_code == 201 and res.get_json()["status"] == "pending"
    [mail] = outbox
    assert mail["To"] == "carol@example.com" and mail["Reply-To"] == "support@coresync.me"
    assert mail["Subject"] == f"Re: Can't add a goal [#{ticket['ref']}]"
    text = mail.get_body(("plain",)).get_content()
    assert "Fixed today." in text and "Hola, Carol" in text                   # the user's language
    stored = db[COLLECTION].find_one({"_id": ticket["_id"]})
    assert [m["from"] for m in stored["messages"]] == ["user", "staff"] and stored["messages"][1]["author"] == "admin"
    assert db.audit_log.count_documents({"action": "ticket.reply", "target_id": ticket["_id"]}) == 1
    assert client.post(f"{API}/{ticket['_id']}/replies", headers=admin, json={"body": "  "}).status_code == 400


def test_only_admin_access(client, db, ticket, user, headers):
    insert_user(db, user_id="m2", email="m2@example.com", email_verified=True, mfa={"enabled": True})
    grant(db, "m2", "moderator", granted_by="t")
    for h in (headers, auth("m2", mfa=True)):
        assert client.get(API, headers=h).status_code == 403
        assert client.post(f"{API}/{ticket['_id']}/replies", headers=h, json={"body": "x"}).status_code == 403


def test_tickets_are_exported_and_erased_with_the_account(db, ticket):
    from util.account_deletion import OWNED_BY_USER_ID
    assert COLLECTION in OWNED_BY_USER_ID


def test_queued_reply_carries_the_reply_to_header(app, monkeypatch):
    from unittest import mock

    from email_delivery import outbox as outbox_module
    from support.service import send_reply
    sent = []
    monkeypatch.setattr(outbox_module, "runtime", mock.Mock(broker=object()))
    monkeypatch.setattr(outbox_module, "enqueue", lambda actor, *args, **kwargs: sent.append((args[0], kwargs)))
    with app.test_request_context("/"):
        send_reply({"email": "a@example.com", "name": "A", "subject": "S", "ref": "TABCDE"}, "Hi")
    assert sent == [("support_reply", {"headers": {"Reply-To": "support@coresync.me"}})]


# --- in-app feedback widget (I-14.12) --------------------------------------------------------------------------------

WIDGET = "/api/v1/support/tickets"


def _picture(fmt="PNG", size=(40, 30), **save):
    out = io.BytesIO()
    Image.new("RGB", size, (20, 90, 200)).save(out, fmt, **save)
    return out.getvalue()


PNG = _picture()


def _data_url(data, kind="png"):
    import base64
    return f"data:image/{kind};base64," + base64.b64encode(data).decode()


def test_widget_creates_a_ticket_with_metadata_and_screenshot(client, db, admin):
    insert_user(db, user_id="w1", email="wendy@example.com", name="Wendy")
    res = client.post(WIDGET, headers=auth("w1"), json={
        "type": "bug", "body": "The report chart is empty\nafter I add a goal.",
        "context": {"app_version": "1.4.0", "route": "/app/report", "locale": "en", "theme": "dark",
                    "request_id": "r-123", "email": "leak@example.com", "nested": {"x": 1}},
        "screenshot": _data_url(PNG)})
    assert res.status_code == 201
    out = res.get_json()
    assert out["ref"].startswith("T") and out["status"] == "open"
    ticket = db[COLLECTION].find_one({"_id": out["_id"]})
    assert (ticket["user_id"], ticket["email"], ticket["source"], ticket["type"]) == \
        ("w1", "wendy@example.com", "widget", "bug")
    assert ticket["subject"] == "The report chart is empty"
    assert ticket["context"] == {"app_version": "1.4.0", "route": "/app/report", "locale": "en", "theme": "dark",
                                 "request_id": "r-123"}
    shot = ticket["attachments"][0]
    assert shot["content_type"] == "image/webp" and shot["size"] == len(shot["data"])      # saved again, not the upload

    # Staff see the metadata but not the bytes, and download the screenshot separately (audited).
    detail = client.get(f"{API}/{out['_id']}", headers=admin).get_json()
    assert "data" not in detail["attachments"][0]
    assert all("data" not in a for t in client.get(API, headers=admin).get_json()["items"]
               for a in t.get("attachments", []))
    file = client.get(f"{API}/{out['_id']}/attachments/{shot['_id']}", headers=admin)
    assert file.status_code == 200 and file.mimetype == "image/webp" and Image.open(io.BytesIO(file.data)).size == (40, 30)
    assert file.headers["Content-Disposition"].startswith("attachment;")
    assert file.headers["X-Content-Type-Options"] == "nosniff"
    assert db.audit_log.find_one({"action": "ticket.attachment"})["after"]["attachment_id"] == shot["_id"]
    assert client.get(f"{API}/{out['_id']}/attachments/nope", headers=admin).status_code == 404


@pytest.mark.parametrize("payload, field", [
    ({"type": "support", "body": "x"}, "type"),
    ({"type": "feedback", "body": "  "}, "body"),
    ({"type": "feedback", "body": "x", "context": "route"}, "context"),
    ({"type": "feedback", "body": "x", "subject": 5}, "subject"),
    ({"type": "feedback", "body": "x", "screenshot": "data:image/png;base64,aGVsbG8="}, "screenshot"),   # not a PNG
    ({"type": "feedback", "body": "x", "screenshot": "data:image/svg+xml;base64,PHN2Zz4="}, "screenshot"),
    ({"type": "feedback", "body": "x", "screenshot": "https://example.com/a.png"}, "screenshot"),
])
def test_widget_validation(client, db, payload, field):
    insert_user(db, user_id="w2", email="w2@example.com")
    res = client.post(WIDGET, headers=auth("w2"), json=payload)
    assert res.status_code == 400 and res.get_json()["fields"][0]["field"] == field
    assert db[COLLECTION].count_documents({}) == 0


@pytest.mark.parametrize("fmt, kind", [("PNG", "png"), ("JPEG", "jpeg"), ("WEBP", "webp")])
def test_screenshot_is_rebuilt_from_its_pixels(fmt, kind):
    exif = Image.Exif()
    exif[0x010E] = "secret-metadata"
    shot = decode_screenshot(_data_url(_picture(fmt, exif=exif) + b"<script>hidden</script>", kind))
    stored = Image.open(io.BytesIO(shot["data"]))
    assert stored.format == "WEBP" and stored.size == (40, 30) and not dict(stored.getexif())
    assert b"secret-metadata" not in shot["data"] and b"hidden" not in shot["data"]


def test_screenshot_must_be_readable_and_of_the_declared_type():
    for data, kind in ((PNG, "jpeg"), (b"\x89PNG\r\n\x1a\n" + b"\x00" * 64, "png"), (PNG[:-30], "png")):
        with pytest.raises(InvalidScreenshot):
            decode_screenshot(_data_url(data, kind))


def test_a_huge_screenshot_is_scaled_down():
    shot = decode_screenshot(_data_url(_picture(size=(1000, 20_000))))
    width, height = Image.open(io.BytesIO(shot["data"])).size
    assert height <= 16_383 and width * height <= SCREENSHOT_PIXELS and abs(height / width - 20) < 0.2


def test_a_picture_the_encoder_refuses_is_halved_then_rejected(monkeypatch):
    real, sizes = service.webp_bytes, []

    def picky(image, *args, **kwargs):
        sizes.append(image.size)
        if image.width > limit:
            raise ValueError("encoding error 6")
        return real(image, *args, **kwargs)

    monkeypatch.setattr(service, "webp_bytes", picky)
    limit = 20
    assert Image.open(io.BytesIO(decode_screenshot(_data_url(PNG))["data"])).size == (20, 15)
    limit = 10
    with pytest.raises(InvalidScreenshot):
        decode_screenshot(_data_url(PNG))
    assert sizes == [(40, 30), (20, 15)] * 2


def test_the_proxy_lets_the_largest_screenshot_through():
    """B-127: base64 makes a 2 MB picture a third larger."""
    root = Path(__file__).resolve().parents[2]
    for name in ("default.conf", "18-app-vhosts.sh"):
        limits = [int(m) for m in re.findall(r"client_max_body_size (\d+)m;", (root / "proxy" / name).read_text())]
        assert max(limits) * 1024 * 1024 >= MAX_REQUEST


def test_widget_needs_sign_in_and_rejects_big_screenshots(client, db):
    assert client.post(WIDGET, json={"type": "feedback", "body": "hi"}).status_code == 401
    insert_user(db, user_id="w3", email="w3@example.com")
    just_over = _data_url(PNG + b"\x00" * (2 * 1024 * 1024))
    res = client.post(WIDGET, headers=auth("w3"), json={"type": "feedback", "body": "x", "screenshot": just_over})
    assert res.status_code == 400 and res.get_json()["fields"][0]["field"] == "screenshot"
    huge = _data_url(PNG + b"\x00" * (3 * 1024 * 1024))
    assert client.post(WIDGET, headers=auth("w3"), json={"type": "feedback", "body": "x", "screenshot": huge}
                       ).status_code == 413


def test_widget_subject_defaults_and_custom(client, db):
    insert_user(db, user_id="w4", email="w4@example.com")
    long = "word " * 40
    res = client.post(WIDGET, headers=auth("w4"), json={"type": "feature", "body": long}).get_json()
    assert db[COLLECTION].find_one({"_id": res["_id"]})["subject"].endswith("…")
    res = client.post(WIDGET, headers=auth("w4"), json={"type": "feedback", "body": "b", "subject": " Nice "}).get_json()
    assert db[COLLECTION].find_one({"_id": res["_id"]})["subject"] == "Nice"
