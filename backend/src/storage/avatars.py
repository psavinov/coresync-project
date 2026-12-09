"""Avatar upload pipeline (I-05.12, plans/05 §5.3): presigned upload, re-encode, private signed URLs.

    POST   /users/<id>/avatar/upload-url {content_type, size}  → {upload: {url, method, headers, expires_in},
                                                                   upload_id, max_bytes}
    (the browser PUTs the file straight to `upload.url`: S3 presigned, or the API's signed GridFS URL)
    POST   /users/<id>/avatar/confirm {upload_id}             → {avatar_url}
    DELETE /users/<id>/avatar                                  → 204, back to the generated pattern (I-05.13)
    GET    /api/v1/avatars/<token>                             the picture (GridFS) or a redirect to it (S3)

Checks: JPEG, PNG or WebP, at most 2 MB, both declared (upload-url) and verified on confirm, where the file is
decoded with Pillow (at most 40 megapixels, so a small file can't expand into a memory bomb) and must really be the
declared format. It is then turned upright (EXIF orientation), centre-cropped to a square, scaled to 256 px and
re-encoded as WebP from the raw pixels, so no metadata survives (EXIF, GPS, XMP, ICC, comments). The result gets a
random key under the user's prefix (`u/<id>/avatar/<random>.webp`, deleted with the account); the upload itself and
the previous avatar are deleted. Processing is synchronous: a 256 px re-encode takes milliseconds.

Serving: responses carry `avatar_url`, never the key. The URL is an API address with a signed token naming the key
and an expiry rounded up to the hour (valid 1–2 hours), so the same URL repeats within an hour (ETag polling and the
browser cache keep working) and stops working soon after the person removed it or stopped being a contact. Who
gets the URL is decided where profiles are serialized (`db/serializers.py`): the owner, contacts, moderators.
"""
import io
import json
import secrets
import time

from flask import Blueprint, Response, current_app, g, redirect
from itsdangerous import BadSignature, URLSafeSerializer

from db.connection import get_db
from decorator.returns_json import returns_json
from decorator.token_required import token_required
from storage import PUT_EXPIRES, StorageError, check_key, get_storage, user_prefix
from util.http import error, json_body
from util.profiles import ensure_profile
from util.rate_limit import rate_limit
from util.time_util import utcnow

bp = Blueprint("avatars", __name__)

TYPES = {"image/jpeg": "JPEG", "image/png": "PNG", "image/webp": "WEBP"}
MAX_BYTES = 2 * 1024 * 1024
MAX_PIXELS = 40_000_000
SIZE = 256
QUALITY = 85
URL_BUCKET = 3600
URL_PREFIX = "/api/v1/avatars/"
UPLOAD_SALT, URL_SALT = "coresync-avatar-upload", "coresync-avatar-url"


class InvalidImage(ValueError):
    pass


# --- processing ---------------------------------------------------------------------------------------------------

def process_image(data, content_type):
    """WebP bytes of the cleaned 256 px square. InvalidImage when it isn't a decodable image of the declared type."""
    from PIL import Image, ImageOps
    Image.MAX_IMAGE_PIXELS = MAX_PIXELS
    try:
        with Image.open(io.BytesIO(data)) as probe:
            if probe.format != TYPES.get(content_type):
                raise InvalidImage(f"not a {content_type} file")
            if probe.width * probe.height > MAX_PIXELS:
                raise InvalidImage("too many pixels")
            probe.verify()
        with Image.open(io.BytesIO(data)) as img:
            img.seek(0)                                    # animated WebP/PNG: the first frame
            img = ImageOps.exif_transpose(img)             # upright before the orientation tag is dropped
            mode = "RGBA" if img.mode in ("RGBA", "LA", "PA") or "transparency" in img.info else "RGB"
            img = ImageOps.fit(img.convert(mode), (SIZE, SIZE), Image.Resampling.LANCZOS)
            clean = Image.frombytes(mode, img.size, img.tobytes())   # pixels only: no info, EXIF, ICC or XMP
    except InvalidImage:
        raise
    except Exception as exc:                               # truncated, corrupt, decompression bomb, unknown format
        raise InvalidImage("not a readable image") from exc
    out = io.BytesIO()
    clean.save(out, "WEBP", quality=QUALITY, method=4)
    return out.getvalue()


# --- signed URLs --------------------------------------------------------------------------------------------------

def _serializer(salt, secret=None):
    return URLSafeSerializer(secret or current_app.config["secret_key"], salt=salt)


def _loads(salt, token):
    for secret in (current_app.config["secret_key"], current_app.config.get("secret_key_previous")):
        if secret:
            try:
                claims = _serializer(salt, secret).loads(token)
                return claims if isinstance(claims, dict) else None
            except BadSignature:
                continue
    return None


def _base_url():
    return (current_app.config.get("api_base_url") or current_app.config.get("app_base_url")
            or "http://localhost:8000").rstrip("/")


def avatar_url(key, now=None):
    """Signed, private URL of a stored avatar; None without one."""
    if not key:
        return None
    expires = (int(now or time.time()) // URL_BUCKET + 2) * URL_BUCKET
    return _base_url() + URL_PREFIX + _serializer(URL_SALT).dumps({"k": key, "x": expires})


def profile_avatar_url(profile):
    return avatar_url((profile or {}).get("avatar_key"))


@bp.route(URL_PREFIX + "<token>", methods=["GET"])
@rate_limit(600, 60, "avatar_get")
def get_avatar(token):
    claims = _loads(URL_SALT, token)
    now = time.time()
    if not claims or int(claims.get("x") or 0) < now:
        return error(404, "Not found.", code="NOT_FOUND")
    store, max_age = get_storage(), max(0, min(int(claims["x"] - now), URL_BUCKET))
    if store.name != "gridfs":                             # S3: a short presigned URL, cached a little less long
        response = redirect(store.presigned_get(claims["k"]), code=302)
        response.headers["Cache-Control"] = "private, max-age=240"
        return response
    found = store.get(claims["k"])
    if found is None:
        return error(404, "Not found.", code="NOT_FOUND")
    return Response(found.data, mimetype=found.content_type, headers={
        "X-Content-Type-Options": "nosniff", "Cache-Control": f"private, max-age={max_age}",
        "Content-Security-Policy": "default-src 'none'; sandbox", "Cross-Origin-Resource-Policy": "cross-origin"})


# --- upload -------------------------------------------------------------------------------------------------------

def _upload_prefix(user_id):
    return f"{user_prefix(user_id)}avatar-upload/"


@bp.route("/users/<user_id>/avatar/upload-url", methods=["POST"])
@rate_limit(20, 3600, "avatar_upload")
@returns_json
@token_required
def upload_url(user_id):
    body = json_body()
    content_type, size = str(body.get("content_type") or "").lower(), body.get("size")
    if content_type not in TYPES:
        return error(415, "Use a JPEG, PNG or WebP picture.", code="UNSUPPORTED_MEDIA_TYPE",
                     fields=[{"field": "content_type", "rule": "enum"}], allowed=list(TYPES))
    if not isinstance(size, int) or isinstance(size, bool) or size <= 0:
        return error(400, "Give the file size in bytes.", code="VALIDATION_ERROR", fields=[{"field": "size", "rule": "required"}])
    if size > MAX_BYTES:
        return error(413, "The picture is larger than 2 MB.", code="PAYLOAD_TOO_LARGE", max_bytes=MAX_BYTES)
    store = get_storage()
    store.delete_prefix(_upload_prefix(user_id))           # one pending upload at a time; no orphans pile up
    key = f"{_upload_prefix(user_id)}{secrets.token_hex(16)}"
    upload = store.presigned_put(key, content_type, size=size)
    upload_id = _serializer(UPLOAD_SALT).dumps({"k": key, "ct": content_type, "u": user_id,
                                                "x": int(time.time()) + PUT_EXPIRES + 120})
    return json.dumps({"upload": upload, "upload_id": upload_id, "max_bytes": MAX_BYTES}), 201


@bp.route("/users/<user_id>/avatar/confirm", methods=["POST"])
@rate_limit(20, 3600, "avatar_confirm")
@returns_json
@token_required
def confirm(user_id):
    claims = _loads(UPLOAD_SALT, str(json_body().get("upload_id") or ""))
    if not claims or claims.get("u") != user_id or int(claims.get("x") or 0) < time.time():
        return error(400, "This upload expired. Choose the picture again.", code="UPLOAD_EXPIRED")
    store = get_storage()
    try:
        key = check_key(claims["k"])
    except StorageError:
        return error(400, "This upload expired. Choose the picture again.", code="UPLOAD_EXPIRED")
    head = store.head(key)
    if head is None:
        return error(400, "The picture didn't arrive. Try again.", code="UPLOAD_MISSING")
    if head.size > MAX_BYTES:
        store.delete(key)
        return error(413, "The picture is larger than 2 MB.", code="PAYLOAD_TOO_LARGE", max_bytes=MAX_BYTES)
    found = store.get(key)
    try:
        webp = process_image(found.data, claims["ct"])
    except InvalidImage:
        store.delete(key)
        return error(415, "That file isn't a JPEG, PNG or WebP picture we can read.", code="INVALID_IMAGE")
    new_key = f"{user_prefix(user_id)}avatar/{secrets.token_hex(16)}.webp"
    store.put(new_key, webp, "image/webp")
    store.delete(key)
    db = get_db()
    previous = ensure_profile(db, g.current_user)[0].get("avatar_key")
    db.profiles.update_one({"_id": user_id}, {"$set": {"avatar_key": new_key, "updated_at": utcnow()}})
    if previous and previous != new_key:
        store.delete(previous)
    return json.dumps({"avatar_url": avatar_url(new_key)}), 200


@bp.route("/users/<user_id>/avatar", methods=["DELETE"])
@rate_limit(30, 3600, "avatar_delete")
@returns_json
@token_required
def delete_avatar(user_id):
    db = get_db()
    previous = (db.profiles.find_one({"_id": user_id}, {"avatar_key": 1}) or {}).get("avatar_key")
    if previous:
        get_storage().delete(previous)
        db.profiles.update_one({"_id": user_id}, {"$unset": {"avatar_key": ""}, "$set": {"updated_at": utcnow()}})
    return "", 204
