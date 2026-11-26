"""JWT secret rotation with dual-key verification (I-13.18)."""
import jwt
import pytest

from auth import tokens
from conftest import SECRET, make_token
from config import ConfigError
from email_delivery import bounces, unsubscribe

NEW = "a-brand-new-secret-key-for-rotation-0123456789"


@pytest.fixture
def rotated(app):
    app.config.update(secret_key=NEW, secret_key_previous=SECRET)
    yield app
    app.config.update(secret_key=SECRET, secret_key_previous=None)


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


def test_new_tokens_carry_the_current_kid(app, user):
    with app.test_request_context():
        token = tokens.issue_token(user)
    assert jwt.get_unverified_header(token)["kid"] == tokens.key_id(SECRET)
    assert tokens.key_id(SECRET) not in SECRET and len(tokens.key_id(SECRET)) == 12


def test_old_key_tokens_validate_until_expiry_then_stop(app, client, user):
    with app.test_request_context():
        old_kid = tokens.issue_token(user)                  # signed with SECRET, kid = its fingerprint
    old_no_kid = make_token("u1")                         # issued before I-13.18 (no kid)
    app.config.update(secret_key=NEW, secret_key_previous=SECRET)
    try:
        for token in (old_kid, old_no_kid):
            assert client.get("/users/u1/values", headers=bearer(token)).status_code == 200
        with app.test_request_context():
            fresh = tokens.issue_token(user)
        assert jwt.get_unverified_header(fresh)["kid"] == tokens.key_id(NEW)
        assert client.get("/users/u1/values", headers=bearer(fresh)).status_code == 200
        expired = make_token("u1", minutes=-1)
        assert client.get("/users/u1/values", headers=bearer(expired)).status_code == 401
        app.config["secret_key_previous"] = None          # rotation finished
        assert client.get("/users/u1/values", headers=bearer(old_kid)).status_code == 401
        assert client.get("/users/u1/values", headers=bearer(old_no_kid)).status_code == 401
        assert client.get("/users/u1/values", headers=bearer(fresh)).status_code == 200
    finally:
        app.config.update(secret_key=SECRET, secret_key_previous=None)


def test_unknown_kid_and_forged_tokens_fail(client, user, rotated):
    forged = jwt.encode({"iss": "VGF", "sub": "u1", "exp": 4102444800}, "attacker-key-" * 4, "HS256",
                        headers={"kid": tokens.key_id(NEW)})
    assert client.get("/users/u1/values", headers=bearer(forged)).status_code == 401
    unknown = jwt.encode({"iss": "VGF", "sub": "u1", "exp": 4102444800}, NEW, "HS256", headers={"kid": "nope"})
    assert client.get("/users/u1/values", headers=bearer(unknown)).status_code == 401


def test_links_signed_before_the_rotation_keep_working(app, client, db, user):
    with app.app_context():
        link_token = unsubscribe.make_token("u1", "digest")
        verp = bounces.verp_address("u1")
    app.config.update(secret_key=NEW, secret_key_previous=SECRET)
    try:
        with app.app_context():
            assert unsubscribe.read_token(link_token) == ("u1", "digest")
            assert bounces.user_from_verp(verp) == "u1"
        assert client.post(f"/email/unsubscribe?t={link_token}").status_code == 200
        assert db.users.find_one({"_id": "u1"})["email_preferences"]["digest"] is False
    finally:
        app.config.update(secret_key=SECRET, secret_key_previous=None)


def test_previous_key_is_validated():
    from config import load_config
    from test_cookie_sessions import PROD
    with pytest.raises(ConfigError):
        load_config({**PROD, "SECRET_KEY_PREVIOUS": "short"})
    assert load_config({**PROD, "SECRET_KEY_PREVIOUS": SECRET})["secret_key_previous"] == SECRET
    assert not load_config(PROD).get("secret_key_previous")
