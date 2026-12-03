"""Support tickets (I-14.11): model, admin API (list, status, assignee, reply by email), audited lookups."""
import pytest

from conftest import auth, insert_user, make_admin
from rbac.assignments import grant
from support.service import COLLECTION, create_ticket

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
