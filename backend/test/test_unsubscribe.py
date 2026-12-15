"""One-click unsubscribe (I-11.09)."""
import pytest

from email_delivery import unsubscribe
from email_delivery.sender import EmailMessage


@pytest.fixture
def subscribed(db, user):
    db.users.update_one({"_id": "u1"}, {"$set": {"subscribed_to_news": True}})


def token(app, category="digest", user_id="u1"):
    with app.app_context():
        return unsubscribe.make_token(user_id, category)


def test_headers_only_on_non_transactional_mail(app):
    with app.app_context():
        h = unsubscribe.headers("u1", "digest")
        assert h["List-Unsubscribe-Post"] == "List-Unsubscribe=One-Click"
        assert h["List-Unsubscribe"].startswith("<") and "/email/unsubscribe?t=" in h["List-Unsubscribe"]
        for category in ("transactional", "security", "alert"):
            assert unsubscribe.headers("u1", category) == {}
            with pytest.raises(ValueError):
                unsubscribe.make_token("u1", category)
        mime = EmailMessage(to="a@b.c", subject="s", text="t", headers=h, category="digest").to_mime("x@coresync.me")
        assert mime["List-Unsubscribe-Post"] == "List-Unsubscribe=One-Click"


def test_one_click_post_unsubscribes_without_login(app, client, db, subscribed):
    resp = client.post(f"/email/unsubscribe?t={token(app)}", data={"List-Unsubscribe": "One-Click"})
    assert resp.status_code == 200 and b"unsubscribed" in resp.data
    user = db.users.find_one({"_id": "u1"})
    assert user["email_preferences"]["digest"] is False and user["subscribed_to_news"] is True
    assert not unsubscribe.wants(user, "digest") and unsubscribe.wants(user, "reminders")


def test_get_only_shows_a_confirmation(app, client, db, subscribed):
    resp = client.get(f"/email/unsubscribe?t={token(app, 'marketing')}")
    assert resp.status_code == 200 and b'method="post"' in resp.data and b"product news" in resp.data
    assert "email_preferences" not in db.users.find_one({"_id": "u1"})
    client.post(f"/email/unsubscribe?t={token(app, 'marketing')}")
    user = db.users.find_one({"_id": "u1"})
    assert user["subscribed_to_news"] is False and not unsubscribe.wants(user, "marketing")
    consent = db.consents.find_one({"user_id": "u1", "kind": "marketing"}, sort=[("at", -1)])
    assert consent["granted"] is False and consent["source"] == "unsubscribe_link"


def test_transactional_mail_cannot_be_unsubscribed(app, client, db, subscribed):
    with app.app_context():
        forged = unsubscribe._serializer().dumps({"u": "u1", "c": "security"})
    assert client.post(f"/email/unsubscribe?t={forged}").status_code == 400
    assert unsubscribe.wants({"email_preferences": {"security": False}}, "security") is True


def test_bad_tokens_and_unknown_users(app, client):
    assert client.post("/email/unsubscribe?t=nope").status_code == 400
    assert client.get("/email/unsubscribe").status_code == 400
    assert client.post(f"/email/unsubscribe?t={token(app, user_id='ghost')}").status_code == 400
    tampered = token(app)[:-2] + "xx"
    assert client.post(f"/email/unsubscribe?t={tampered}").status_code == 400


def test_confirmation_page_csp_lets_its_own_form_post(app, client, subscribed):
    """SF-044: the API-wide `form-action 'none'` blocked the button; the page sets its own, still strict, policy."""
    resp = client.get(f"/email/unsubscribe?t={token(app)}")
    directives = dict(d.strip().split(" ", 1) for d in resp.headers["Content-Security-Policy"].split(";"))
    assert directives["form-action"] == "'self'" and directives["default-src"] == "'none'"
    assert directives["frame-ancestors"] == "'none'" and directives["base-uri"] == "'none'"
    assert "script-src" not in directives
    assert len(resp.headers.getlist("Content-Security-Policy")) == 1
