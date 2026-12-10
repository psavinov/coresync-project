"""Object storage (I-05.11, plans/05 §5.3 avatar, plans/00 §5.1): one interface, two backends, chosen by config.

    from storage import get_storage
    store = get_storage()
    store.put("u/u1/avatar/abc.webp", data, "image/webp")
    store.get("u/u1/avatar/abc.webp")            → StoredObject(data, content_type, size) or None
    store.head(key)                             → StoredObject without data, or None
    store.delete(key)
    store.delete_prefix(user_prefix(uid))       → number of objects removed (account erasure)
    store.presigned_put(key, content_type, size=None) → {"url", "method": "PUT", "headers": {...}, "expires_in"}
    store.presigned_get(key)                    → url

STORAGE_BACKEND:

* `s3` (`storage/s3.py`): any S3-compatible service through boto3: RustFS locally (`docker compose --profile
  storage`), the deployment platform's object storage in production. STORAGE_BUCKET, STORAGE_ENDPOINT (empty = AWS),
  STORAGE_PUBLIC_ENDPOINT (the address browsers use for presigned URLs, e.g. http://localhost:9000 while the API talks
  to http://s3:9000), STORAGE_REGION, STORAGE_ACCESS_KEY / STORAGE_SECRET_KEY.
* `gridfs` (default, `storage/gridfs_backend.py`): MongoDB GridFS in the app database, no extra service. Presigned
  URLs are API URLs carrying an HMAC-signed, expiring token (`storage/controller.py`), so callers can't tell the
  backends apart.

Keys are opaque paths chosen by the caller; never put user input in them unchecked (`check_key`). Objects that
belong to a user live under `user_prefix(user_id)` (`u/<user id>/…`, e.g. `u/<id>/avatar/<random>.webp`) and are
deleted with the account (`util/account_deletion`). Presigned PUTs are limited in time, not size, on S3: callers
check `head(key).size` and the type when the client confirms the upload (the avatar flow, I-05.12).
"""
import re
from dataclasses import dataclass

from flask import current_app

EXTENSION_KEY = "coresync_storage"
BACKENDS = ("gridfs", "s3")
PUT_EXPIRES = 300
GET_EXPIRES = 300
KEY_RE = re.compile(r"^[a-z0-9][a-z0-9/_.-]{0,250}$")
PREFIX_RE = re.compile(r"^[a-z0-9][a-z0-9/_.-]{0,250}/$")


class StorageError(Exception):
    pass


@dataclass
class StoredObject:
    key: str
    content_type: str
    size: int
    data: bytes | None = None


def check_key(key):
    if not isinstance(key, str) or not KEY_RE.match(key) or ".." in key or "//" in key:
        raise StorageError(f"invalid storage key: {key!r}")
    return key


def check_prefix(prefix):
    if not isinstance(prefix, str) or not PREFIX_RE.match(prefix) or ".." in prefix or "//" in prefix:
        raise StorageError(f"invalid storage prefix: {prefix!r}")
    return prefix


def user_prefix(user_id):
    """Where a user's own objects live; erased with the account."""
    if not isinstance(user_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", user_id):
        raise StorageError("invalid user id for a storage prefix")
    return f"u/{user_id.lower()}/"


def make_storage(config):
    backend = (config.get("storage_backend") or "gridfs").lower()
    if backend == "s3":
        from storage.s3 import S3Storage
        return S3Storage.from_config(config)
    if backend == "gridfs":
        from storage.gridfs_backend import GridFSStorage
        return GridFSStorage()
    raise StorageError(f"unknown STORAGE_BACKEND {backend!r} (use one of {', '.join(BACKENDS)})")


class InstrumentedStorage:
    """OB-06: counts and times every backend call (`coresync_storage_operations_total{op,outcome,backend}`). Keys,
    prefixes and user ids never reach a label. Delegates everything else untouched."""
    OPS = {"put": "put", "get": "get", "head": "get", "delete": "delete", "delete_prefix": "delete",
           "presigned_put": "sign", "presigned_get": "sign"}

    def __init__(self, store):
        self._store = store

    def __getattr__(self, name):
        attr = getattr(self._store, name)
        op = self.OPS.get(name)
        if op is None or not callable(attr):
            return attr

        def call(*args, **kwargs):
            import time

            import metrics
            backend, started, outcome = self._store.name, time.monotonic(), "ok"
            try:
                return attr(*args, **kwargs)
            except Exception:
                outcome = "error"
                raise
            finally:
                metrics.count("storage_operations_total", op=op, outcome=outcome, backend=backend)
                metrics.observe("storage_operation_duration_seconds", time.monotonic() - started, backend=backend)
        return call


def get_storage(app=None):
    """The app's storage backend, built once per app from its config."""
    app = app or current_app
    store = app.extensions.get(EXTENSION_KEY)
    if store is None:
        store = make_storage(app.config)
        if app.config.get("metrics_enabled"):
            store = InstrumentedStorage(store)
        app.extensions[EXTENSION_KEY] = store
    return store
