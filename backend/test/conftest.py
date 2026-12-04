"""Shared fixtures for the CoreSync backend test suite.

Configuration comes from the environment (never from backend/.env), the app is
built once via `main`, and the Mongo database is swapped for an in-memory
mongomock instance per test.
"""
import datetime
import os
import sys

import bcrypt
import jwt
import mongomock
import pytest

SRC = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src"))
if SRC not in sys.path:
    sys.path.insert(0, SRC)

TEST_ENV = {
    "CORESYNC_ENV_FILE": os.path.join(SRC, "__no_env_file_in_tests__"),
    "DEV_MODE": "false",
    "FLASK_DEBUG": "false",
    "SECRET_KEY": "test-secret-key-that-is-long-enough-0123456789",
    "RATELIMIT_ENABLED": "false",  # covered explicitly in test_hardening.py
    "EVENTS_IN_API": "true",       # /events/* on the test app (I-08.09)
    "EMAIL_BACKEND": "memory",     # sent emails land in get_email_sender(APP).outbox
}
os.environ.update(TEST_ENV)

import main  # noqa: E402  (builds the app via create_app())
from flask.testing import FlaskClient  # noqa: E402

APP = main.app

# I-15.01: every route answers under /api/v1 and, for one release, at its old path. Tests are written with the old
# paths; by default the test client sends them to /api/v1, and `TEST_API_PATHS=legacy` runs the suite against the
# old paths instead (`make backend` runs both).
API_PATHS = os.environ.get("TEST_API_PATHS", "v1")
API_PREFIX = "" if API_PATHS == "legacy" else "/api/v1"
COOKIE_PATH = f"{API_PREFIX}/auth"            # the refresh cookie the requests above carry


def versioned(path):
    from util.api_version import PREFIX, _skip
    if not API_PREFIX or not isinstance(path, str) or not path.startswith("/") or _skip(path.split("?")[0]):
        return path
    return PREFIX + path


class VersionedClient(FlaskClient):
    def open(self, *args, **kwargs):
        if args and isinstance(args[0], str):
            args = (versioned(args[0]), *args[1:])
        elif isinstance(kwargs.get("path"), str):
            kwargs["path"] = versioned(kwargs["path"])
        return super().open(*args, **kwargs)


APP.test_client_class = VersionedClient
SECRET = APP.config["secret_key"]


@pytest.fixture
def app():
    APP.config.update(TESTING=True)
    return APP


@pytest.fixture
def db(monkeypatch):
    """Fresh in-memory database for every app created during the test.

    `MongoClient` is swapped for a mongomock client, so `get_db()` follows the
    real code path (per-app cache + index creation).
    """
    from db import connection
    client = mongomock.MongoClient()
    monkeypatch.setenv("SUGGESTIONS_SEED", "0")   # I-03.04: tests start with an empty template catalogue
    monkeypatch.setattr(connection, "MongoClient", lambda *args, **kwargs: client)
    APP.extensions.pop(connection.EXTENSION_KEY, None)
    database = client.get_database(APP.config["database_name"])
    from migrations import MigrationRunner
    MigrationRunner(database).upgrade()   # indexes etc., as `python -m migrations upgrade` would
    from flags import service as flag_service
    from rbac import service
    service.CACHE.clear()                 # entitlement cache keys repeat across fresh databases
    flag_service.CACHE.clear()            # so do flag_settings versions (I-14.08)
    yield database
    service.CACHE.clear()
    flag_service.CACHE.clear()
    APP.extensions.pop(connection.EXTENSION_KEY, None)


@pytest.fixture
def app_ctx(app):
    """An application context for code that reads `current_app` (e.g. the chat keyring, I-13.19)."""
    with app.app_context():
        yield app


@pytest.fixture
def outbox(app):
    """Emails sent during the test (memory backend), as email.message.EmailMessage objects."""
    from email_delivery import get_email_sender
    sender = get_email_sender(app)
    sender.outbox.clear()
    yield sender.outbox
    sender.outbox.clear()


@pytest.fixture
def client(app, db):
    return app.test_client()


def make_token(user_id, minutes=45, secret=SECRET, **extra):
    payload = {
        "iss": "VGF",
        "aud": "coresync-api",
        "token_use": "access",
        "sub": user_id,
        "exp": datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(minutes=minutes),
        # Real tokens always carry the login time (I-07.08); pass auth_time=<old> / None to test re-auth.
        "auth_time": int(datetime.datetime.now(datetime.timezone.utc).timestamp()),
    }
    payload.update(extra)
    return jwt.encode(payload, secret, "HS256")


def auth(user_id, **kwargs):
    return {"Authorization": f"Bearer {make_token(user_id, **kwargs)}"}


def insert_user(db, user_id="u1", email="user@example.com", password="secret123", **overrides):
    doc = {
        "_id": user_id,
        "name": "Test User",
        "email": email,
        "source": "CORESYNC",
        "password": bcrypt.hashpw(password.encode(), bcrypt.gensalt(rounds=4)).decode(),
        "agreed_with_terms": True,
        "subscribed_to_news": False,
        "create_date": datetime.datetime(2024, 1, 1),
        "last_modified_date": datetime.datetime(2024, 1, 1),
    }
    doc.update(overrides)
    db.users.insert_one(doc)
    return doc


def default_role(db, role):
    """Every user implicitly holds `role` (I-07.14): for tests of paid features that aren't about the gate."""
    from rbac.service import bump_global_version
    db.rbac_settings.update_one({"_id": "global"}, {"$set": {"default_role": role}})
    bump_global_version(db)


def make_admin(db, user_id="admin", email="admin@example.com"):
    """A verified user with two-step verification holding the `admin` role (I-07.09, I-13.05); returns auth headers
    for a fresh login that passed the second factor."""
    from rbac.assignments import grant
    insert_user(db, user_id=user_id, email=email, email_verified=True, mfa={"enabled": True})
    grant(db, user_id, "admin", granted_by="test")
    return auth(user_id, mfa=True)


@pytest.fixture
def user(db):
    return insert_user(db)


@pytest.fixture
def headers(user):
    return auth(user["_id"])


@pytest.fixture
def other_user(db):
    return insert_user(db, user_id="u2", email="other@example.com")
