"""GridFS backend (I-05.11): objects in the app's MongoDB (`storage.files` / `storage.chunks`), no extra service.

One file per key (a put replaces the previous version). Presigned URLs point at the API (`storage/controller.py`)
with a signed, expiring token naming the key, the operation and (for PUT) the content type.
"""
import time

from bson import Binary, ObjectId
from flask import current_app
from itsdangerous import BadSignature, URLSafeSerializer

from db.connection import get_db
import re

from storage import GET_EXPIRES, PUT_EXPIRES, StoredObject, check_key, check_prefix
from util.time_util import utcnow

BUCKET = "storage"
TOKEN_SALT = "coresync-storage-url"
URL_PREFIX = "/api/v1/storage/"
CHUNK_SIZE = 255 * 1024


def _serializer(secret=None):
    return URLSafeSerializer(secret or current_app.config["secret_key"], salt=TOKEN_SALT)


def make_token(key, op, content_type=None, expires=PUT_EXPIRES, now=None):
    deadline = int((now or time.time()) + expires)
    return _serializer().dumps({"k": check_key(key), "op": op, "ct": content_type, "x": deadline})


def read_token(token, op, now=None):
    """{"k", "op", "ct", "x"} for a valid, unexpired token of this operation, else None. Tokens signed with the
    previous SECRET_KEY still work while keys rotate (I-13.18)."""
    for secret in (current_app.config["secret_key"], current_app.config.get("secret_key_previous")):
        if not secret:
            continue
        try:
            claims = _serializer(secret).loads(token)
        except BadSignature:
            continue
        if not isinstance(claims, dict) or claims.get("op") != op or int(claims.get("x") or 0) < (now or time.time()):
            return None
        return claims
    return None


def _base_url():
    return (current_app.config.get("api_base_url") or current_app.config.get("app_base_url")
            or "http://localhost:8000").rstrip("/")


class GridFSStorage:
    """GridFS on-disk layout (`<bucket>.files` + `<bucket>.chunks`, 255 KiB chunks), written directly so it also
    runs on mongomock in tests; drivers and `mongofiles` read these files as usual."""
    name = "gridfs"

    def _files(self):
        return get_db()[f"{BUCKET}.files"]

    def _chunks(self):
        return get_db()[f"{BUCKET}.chunks"]

    def _find(self, key):
        return self._files().find_one({"filename": check_key(key)}, sort=[("uploadDate", -1)])

    def put(self, key, data, content_type):
        check_key(key)
        old = [f["_id"] for f in self._files().find({"filename": key}, {"_id": 1})]
        file_id = ObjectId()
        chunks = [{"files_id": file_id, "n": n, "data": Binary(data[i:i + CHUNK_SIZE])}
                  for n, i in enumerate(range(0, len(data), CHUNK_SIZE))]
        if chunks:
            self._chunks().insert_many(chunks)
        # The files document last: a reader never sees a file whose chunks aren't all there.
        self._files().insert_one({"_id": file_id, "length": len(data), "chunkSize": CHUNK_SIZE,
                                  "uploadDate": utcnow(), "filename": key, "metadata": {"content_type": content_type}})
        self._remove(old)
        return StoredObject(key, content_type, len(data))

    def _remove(self, file_ids):
        if file_ids:
            self._files().delete_many({"_id": {"$in": file_ids}})
            self._chunks().delete_many({"files_id": {"$in": file_ids}})

    @staticmethod
    def _type(found):
        return (found.get("metadata") or {}).get("content_type") or "application/octet-stream"

    def head(self, key):
        found = self._find(key)
        return StoredObject(key, self._type(found), found["length"]) if found else None

    def get(self, key):
        found = self._find(key)
        if found is None:
            return None
        data = b"".join(bytes(c["data"]) for c in self._chunks().find({"files_id": found["_id"]}).sort("n", 1))
        return StoredObject(key, self._type(found), len(data), data)

    def delete(self, key):
        self._remove([f["_id"] for f in self._files().find({"filename": check_key(key)}, {"_id": 1})])

    def delete_prefix(self, prefix):
        ids = [f["_id"] for f in self._files().find({"filename": {"$regex": "^" + re.escape(check_prefix(prefix))}},
                                                     {"_id": 1})]
        self._remove(ids)
        return len(ids)

    def presigned_put(self, key, content_type, expires=PUT_EXPIRES, size=None):   # size: S3 signs it; here put_object caps it
        url = _base_url() + URL_PREFIX + make_token(key, "put", content_type, expires)
        return {"url": url, "method": "PUT", "headers": {"Content-Type": content_type}, "expires_in": expires}

    def presigned_get(self, key, expires=GET_EXPIRES):
        return _base_url() + URL_PREFIX + make_token(key, "get", None, expires)
