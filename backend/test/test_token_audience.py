"""Access tokens carry an audience and a token type, and the verifier requires them (B-022)."""
import datetime

import jwt
import pytest

from auth import tokens
from conftest import SECRET, make_token

VALUES = "/users/u1/values"


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


def test_issued_tokens_carry_audience_and_token_use(app, user):
    with app.test_request_context():
        token = tokens.issue_token(user)
    claims = jwt.decode(token, SECRET, algorithms=["HS256"], audience="coresync-api")
    assert claims["aud"] == tokens.AUDIENCE == "coresync-api"
    assert claims["token_use"] == "access"


def test_issued_token_is_accepted(app, client, user):
    with app.test_request_context():
        token = tokens.issue_token(user)
    assert client.get(VALUES, headers=bearer(token)).status_code == 200


@pytest.mark.parametrize("extra", [
    {"aud": "coresync-mobile"},                         # another audience
    {"aud": ["coresync-links"]},
    {"token_use": "refresh"},                           # right audience, not an access token
    {"token_use": None},
    {"aud": None},
])
def test_other_tokens_signed_with_the_same_key_are_refused(client, user, extra):
    token = make_token("u1", **extra)
    assert client.get(VALUES, headers=bearer(token)).status_code == 401


def test_audience_list_containing_the_api_is_accepted(client, user):
    token = make_token("u1", aud=["coresync-api", "coresync-events"])
    assert client.get(VALUES, headers=bearer(token)).status_code == 200


def _legacy_token():
    """Issued before B-022: no `aud`, no `token_use`."""
    now = datetime.datetime.now(datetime.timezone.utc)
    return jwt.encode({"iss": "VGF", "sub": "u1", "exp": now + datetime.timedelta(minutes=10)}, SECRET, "HS256")


def test_legacy_tokens_work_until_the_cutoff_then_stop(client, user, monkeypatch):
    legacy = _legacy_token()
    future = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=1)
    monkeypatch.setattr(tokens, "LEGACY_ACCESS_TOKENS_UNTIL", future)
    assert client.get(VALUES, headers=bearer(legacy)).status_code == 200
    past = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(seconds=1)
    monkeypatch.setattr(tokens, "LEGACY_ACCESS_TOKENS_UNTIL", past)
    assert client.get(VALUES, headers=bearer(legacy)).status_code == 401


def test_events_service_requires_the_audience_too(client, user):
    """The events blueprint authenticates through the same verifier."""
    wrong = make_token("u1", aud="coresync-mobile")
    resp = client.get("/events/stream", headers=bearer(wrong))
    assert resp.status_code == 401
