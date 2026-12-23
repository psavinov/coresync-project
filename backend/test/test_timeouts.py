"""BR-02: outbound calls have bounded waits."""
from unittest import mock

import pytest
from google.auth.exceptions import TransportError

from util import google_auth


def test_google_key_fetch_is_bounded_and_an_outage_reads_as_a_bad_credential():
    with mock.patch("google.auth.transport.requests.Request.__call__", return_value="resp") as call:
        google_auth._REQUEST("https://www.googleapis.com/oauth2/v1/certs")
        google_auth._REQUEST("https://www.googleapis.com/oauth2/v1/certs", timeout=120)
    assert [c.kwargs["timeout"] for c in call.call_args_list] == [5, 5]
    with mock.patch.object(google_auth.id_token, "verify_oauth2_token", side_effect=TransportError("timed out")):
        with pytest.raises(ValueError, match="Google keys unavailable"):
            google_auth.verify_google_id_token("cred", "client")


@pytest.mark.parametrize("client_id", ["", None])
def test_google_tokens_are_refused_without_a_client_id(client_id):
    """google-auth skips the audience check for None: an unconfigured server must not accept anybody's token."""
    with mock.patch.object(google_auth.id_token, "verify_oauth2_token", return_value={"sub": "g-1"}) as verify:
        with pytest.raises(ValueError, match="GOOGLE_CLIENT_ID"):
            google_auth.verify_google_id_token("cred", client_id)
    verify.assert_not_called()


def test_mongo_client_has_connect_and_socket_timeouts(app, monkeypatch):
    from db import connection
    seen = {}

    class FakeClient:
        def __init__(self, uri, **kwargs):
            seen.update(kwargs)

        def get_database(self, name):
            return mock.MagicMock()

    monkeypatch.setattr(connection, "MongoClient", FakeClient)
    monkeypatch.setattr(connection, "prepare_database", lambda app, db: None)
    app.extensions.pop(connection.EXTENSION_KEY, None)
    connection.get_db(app)
    app.extensions.pop(connection.EXTENSION_KEY, None)
    assert seen["connectTimeoutMS"] == 5000 and seen["socketTimeoutMS"] == 60000
