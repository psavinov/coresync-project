"""Google ID-token verification with a bounded wait (BR-02).

`google.auth.transport.requests.Request()` fetches Google's signing keys with a 120-second default timeout and a new
connection each time. Sign-in, sign-up and re-authentication with Google use `verify_google_id_token` instead: one
shared session (keep-alive) and a 5-second timeout, so a slow Google answer fails the request quickly with the
usual "invalid Google credential" error instead of holding a worker.
"""
import requests
from google.auth.exceptions import TransportError
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token

TIMEOUT_SECONDS = 5


class _BoundedRequest(google_requests.Request):
    def __call__(self, url, method="GET", body=None, headers=None, timeout=None, **kwargs):
        return super().__call__(url, method=method, body=body, headers=headers,
                                timeout=min(timeout or TIMEOUT_SECONDS, TIMEOUT_SECONDS), **kwargs)


_REQUEST = _BoundedRequest(session=requests.Session())


def verify_google_id_token(credential, client_id):
    """`id_token.verify_oauth2_token` with the bounded transport. Raises ValueError for a bad token and also when
    Google's keys can't be fetched in time, so callers answer with their usual error instead of a 500."""
    try:
        return id_token.verify_oauth2_token(credential, _REQUEST, client_id)
    except TransportError as exc:
        raise ValueError(f"Google keys unavailable: {type(exc).__name__}") from exc
