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
    "GOOGLE_CLIENT_ID": "test-client-id.apps.googleusercontent.com",   # without one every Google token is refused
    "RATELIMIT_ENABLED": "false",  # covered explicitly in test_hardening.py
    "EVENTS_IN_API": "true",       # /events/* on the test app (I-08.09)
    "EMAIL_BACKEND": "memory",     # sent emails land in get_email_sender(APP).outbox
    "METRICS_STRICT": "true",      # OB-02: a metric call with an unknown name or label raises instead of logging
}
os.environ.update(TEST_ENV)

import main  # noqa: E402  (builds the app via create_app())
import contract_plugin  # noqa: E402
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
        response = super().open(*args, **kwargs)
        contract_plugin.record(APP, response.request.method, response.request.path, response)   # opt-in (CS-02)
        return response


APP.test_client_class = VersionedClient


def pytest_sessionfinish(session):
    contract_plugin.finish(session)


# I-12.19: `CAPTURE_QUERIES=<file>` records every read made while serving a GET request (collection, filter, sort,
# endpoint) as JSON lines; `python scripts/explain_queries.py <file>` then explains them against a real MongoDB.
if os.environ.get("CAPTURE_QUERIES"):
    import json as _json
    from bson import json_util as _json_util
    from flask import has_request_context, request as _request
    from mongomock.collection import Collection as _Collection

    _capture = open(os.environ["CAPTURE_QUERIES"], "a", encoding="utf-8")

    _nested = []                                            # mongomock runs aggregate() through find()

    def _record(op, collection, filter_, sort=None, pipeline=None):
        if _nested or not has_request_context() or _request.method != "GET" or _request.url_rule is None:
            return
        _capture.write(_json.dumps({"endpoint": _request.url_rule.rule, "op": op, "collection": collection.name,
                                    "filter": filter_ or {}, "sort": sort, "pipeline": pipeline},
                                   default=_json_util.default) + "\n")

    class _Recorded:
        """Cursor proxy that notes `.sort()` before the query runs."""
        def __init__(self, cursor, collection, filter_):
            self._cursor, self._collection, self._filter, self._sort, self._done = cursor, collection, filter_, None, False

        def sort(self, key, direction=None):
            self._sort = [[key, direction or 1]] if isinstance(key, str) else [list(k) for k in key]
            self._cursor = self._cursor.sort(key, direction) if direction is not None else self._cursor.sort(key)
            return self

        def _flush(self):
            if not self._done:
                self._done = True
                _record("find", self._collection, self._filter, self._sort)

        def __iter__(self):
            self._flush()
            return self

        def __next__(self):
            self._flush()
            return next(self._cursor)

        def __getitem__(self, index):
            self._flush()
            return self._cursor[index]

        def __getattr__(self, name):
            attr = getattr(self._cursor, name)
            if callable(attr) and name in ("limit", "skip", "batch_size", "hint", "collation", "max_time_ms"):
                def chain(*a, **k):
                    self._cursor = attr(*a, **k)
                    return self
                return chain
            self._flush()
            return attr

    _orig_find, _orig_find_one = _Collection.find, _Collection.find_one
    _orig_count, _orig_aggregate, _orig_distinct = _Collection.count_documents, _Collection.aggregate, _Collection.distinct

    def _find(self, filter=None, *a, **k):
        return _Recorded(_orig_find(self, filter, *a, **k), self, filter)

    def _find_one(self, filter=None, *a, **k):
        _record("find_one", self, filter if isinstance(filter, dict) else {"_id": filter}, k.get("sort"))
        return _orig_find_one(self, filter, *a, **k)

    def _count(self, filter, *a, **k):
        _record("count", self, filter)
        return _orig_count(self, filter, *a, **k)

    def _aggregate(self, pipeline, *a, **k):
        _record("aggregate", self, None, pipeline=pipeline)
        _nested.append(1)
        try:
            return list(_orig_aggregate(self, pipeline, *a, **k))
        finally:
            _nested.pop()

    def _distinct(self, key, filter=None, *a, **k):
        _record("distinct", self, filter)
        return _orig_distinct(self, key, filter, *a, **k)

    _Collection.find, _Collection.find_one, _Collection.count_documents = _find, _find_one, _count
    _Collection.aggregate, _Collection.distinct = _aggregate, _distinct
SECRET = APP.config["secret_key"]


@pytest.fixture
def app():
    APP.config.update(TESTING=True)
    return APP


@pytest.fixture
def mongo_clock(monkeypatch):
    """Pin mongomock's clock (`mongomock.utcnow`, which TTL indexes are checked against) to a fixed moment.

    Tests that write TTL-indexed rows stamped with a fixed date (e.g. `NOW = 2026-12-04`) otherwise see them vanish
    once the real calendar passes date + TTL. Call it with the test's "now": `mongo_clock(NOW)`."""
    def pin(when):
        monkeypatch.setattr(mongomock, "utcnow", lambda: when)
    return pin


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
    # BR-17: the `social` rollout flag is seeded dark; tests exercise the social API with it on, like the E2E
    # global setup. test_social_rollout.py covers it off.
    database.flags.update_one({"_id": "social"}, {"$set": {"enabled": True, "rollout": 100, "targeting": {"cohorts": []}}})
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
def bus(app):
    """An in-process pub/sub bus installed on the app for the test (SSE / inbox notifications)."""
    from util.pubsub import InProcessPubSub, set_pubsub
    bus = InProcessPubSub()
    set_pubsub(app, bus)
    yield bus
    set_pubsub(app, None)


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


def set_limit(db, role, key, limit):
    """Change one limit of a stored role (e.g. a plan without AI drafts, now that every built-in plan has some)."""
    set_feature(db, role, key, {"limit": limit})


def set_feature(db, role, key, grant):
    """Change one feature grant of a stored role, e.g. `{"enabled": False}` to test a gate no built-in plan closes."""
    from rbac.service import bump_global_version
    features = db.roles.find_one({"_id": role})["features"]
    features[key] = grant
    db.roles.update_one({"_id": role}, {"$set": {"features": features}})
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
