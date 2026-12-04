"""Signed object URLs for the GridFS backend (I-05.11): what S3 presigned URLs do, served by the API.

    PUT /api/v1/storage/<token>   body = the object; Content-Type must match the signed one; ≤ MAX_UPLOAD bytes
    GET /api/v1/storage/<token>   the object (private cache, nosniff)

Tokens come from `GridFSStorage.presigned_put/get` (signed with SECRET_KEY, expiring, one key and one operation
each). They are bearer credentials for a few minutes, like S3 presigned URLs: no session needed. With the s3 backend
these routes answer 404.
"""
from flask import Blueprint, Response, request

from storage import get_storage
from storage.gridfs_backend import read_token
from util.http import error
from util.rate_limit import rate_limit

bp = Blueprint("storage", __name__)
MAX_UPLOAD = 10 * 1024 * 1024


def _gridfs():
    store = get_storage()
    return store if store.name == "gridfs" else None


@bp.route("/api/v1/storage/<token>", methods=["PUT"])
@rate_limit(30, 60, "storage_put")
def put_object(token):
    store, claims = _gridfs(), read_token(token, "put")
    if store is None or claims is None:
        return error(404, "Not found.", code="NOT_FOUND")
    if (request.content_length or 0) > MAX_UPLOAD:
        return error(413, "The file is too large.", code="PAYLOAD_TOO_LARGE")
    content_type = (request.mimetype or "").lower()
    if claims.get("ct") and content_type != claims["ct"]:
        return error(415, "Unexpected content type.", code="UNSUPPORTED_MEDIA_TYPE")
    data = request.get_data(cache=False)
    if len(data) > MAX_UPLOAD:
        return error(413, "The file is too large.", code="PAYLOAD_TOO_LARGE")
    store.put(claims["k"], data, content_type or "application/octet-stream")
    return Response(status=204)


@bp.route("/api/v1/storage/<token>", methods=["GET"])
@rate_limit(120, 60, "storage_get")
def get_object(token):
    store, claims = _gridfs(), read_token(token, "get")
    found = store.get(claims["k"]) if store is not None and claims is not None else None
    if found is None:
        return error(404, "Not found.", code="NOT_FOUND")
    return Response(found.data, mimetype=found.content_type, headers={
        "X-Content-Type-Options": "nosniff", "Cache-Control": "private, max-age=300",
        "Content-Security-Policy": "default-src 'none'; sandbox"})
