"""Avatar upload pipeline (I-05.12): presigned upload, re-encode with metadata stripped, signed private URLs."""
import io
import json
import time
from urllib.parse import urlsplit

import pytest
from PIL import ExifTags, Image

from conftest import auth, insert_user
from storage import get_storage
from storage.avatars import MAX_BYTES, InvalidImage, avatar_url, process_image


@pytest.fixture
def user(client, db):
    insert_user(db, user_id="u1", email="u1@example.com")
    insert_user(db, user_id="u2", email="u2@example.com")
    client.get("/users/u1/profile", headers=auth("u1"))                     # creates the profile
    return db


def photo(fmt="JPEG", size=(900, 600), gps=True, comment=b"SECRET-COMMENT"):
    img = Image.new("RGB", size, (200, 30, 30))
    img.paste((30, 30, 200), (0, 0, size[0] // 2, size[1]))
    exif = Image.Exif()
    exif[ExifTags.Base.Make] = "SpyCam"
    exif[ExifTags.Base.Orientation] = 6
    if gps:
        info = exif.get_ifd(ExifTags.IFD.GPSInfo)
        info[ExifTags.GPS.GPSLatitudeRef], info[ExifTags.GPS.GPSLatitude] = "N", (40.0, 26.0, 46.0)
        info[ExifTags.GPS.GPSLongitudeRef], info[ExifTags.GPS.GPSLongitude] = "W", (3.0, 42.0, 12.0)
    out = io.BytesIO()
    extra = {"comment": comment} if fmt == "JPEG" else {}
    img.save(out, fmt, exif=exif, **extra)
    return out.getvalue()


def path(url):
    parts = urlsplit(url)
    return parts.path + (f"?{parts.query}" if parts.query else "")


def upload(client, data, content_type="image/jpeg", user="u1", declared=None):
    res = client.post(f"/users/{user}/avatar/upload-url", json={"content_type": content_type,
                                                                "size": declared or len(data)}, headers=auth(user))
    assert res.status_code == 201, res.get_json()
    body = res.get_json()
    put = client.put(path(body["upload"]["url"]), data=data, headers=body["upload"]["headers"])
    assert put.status_code == 204
    return body["upload_id"]


def test_uploaded_gps_exif_is_gone_after_processing(client, user):
    original = photo()
    assert Image.open(io.BytesIO(original)).getexif().get_ifd(ExifTags.IFD.GPSInfo)       # the input has GPS
    res = client.post("/users/u1/avatar/confirm", json={"upload_id": upload(client, original)}, headers=auth("u1"))
    assert res.status_code == 200, res.get_json()
    url = res.get_json()["avatar_url"]
    served = client.get(path(url))
    assert served.status_code == 200 and served.mimetype == "image/webp"
    assert "private" in served.headers["Cache-Control"] and served.headers["X-Content-Type-Options"] == "nosniff"
    img = Image.open(io.BytesIO(served.data))
    assert img.format == "WEBP" and img.size == (256, 256)
    assert not img.getexif() and not img.info.get("exif") and not img.info.get("icc_profile") and not img.info.get("xmp")
    assert b"SpyCam" not in served.data and b"SECRET-COMMENT" not in served.data
    key = user.profiles.find_one({"_id": "u1"})["avatar_key"]
    assert key.startswith("u/u1/avatar/") and key.endswith(".webp") and key not in url
    with client.application.app_context():
        assert get_storage().head(key) is not None
    assert user.storage.files.count_documents({"filename": {"$regex": "avatar-upload"}}) == 0   # upload removed
    profile = client.get("/users/u1/profile", headers=auth("u1")).get_json()
    assert profile["avatar_url"] == url and "avatar_key" not in profile


def test_orientation_is_applied_before_the_tag_is_dropped(app_ctx):
    out = Image.open(io.BytesIO(process_image(photo(size=(400, 200), gps=False), "image/jpeg")))
    # Orientation 6 turns the blue left half into the top half: the top row is blue, the bottom row red.
    top, bottom = out.convert("RGB").getpixel((128, 5)), out.convert("RGB").getpixel((128, 250))
    assert top[2] > top[0] and bottom[0] > bottom[2]


@pytest.mark.parametrize("fmt,ct", [("PNG", "image/png"), ("WEBP", "image/webp")])
def test_png_and_webp_are_accepted(app_ctx, fmt, ct):
    assert Image.open(io.BytesIO(process_image(photo(fmt=fmt), ct))).size == (256, 256)


def test_wrong_type_and_oversized_files_are_rejected(client, user):
    res = client.post("/users/u1/avatar/upload-url", json={"content_type": "image/gif", "size": 10}, headers=auth("u1"))
    assert res.status_code == 415 and res.get_json()["code"] == "UNSUPPORTED_MEDIA_TYPE"
    res = client.post("/users/u1/avatar/upload-url", json={"content_type": "image/svg+xml", "size": 10}, headers=auth("u1"))
    assert res.status_code == 415
    res = client.post("/users/u1/avatar/upload-url", json={"content_type": "image/png", "size": MAX_BYTES + 1},
                      headers=auth("u1"))
    assert res.status_code == 413 and res.get_json()["code"] == "PAYLOAD_TOO_LARGE"
    # A PNG declared as JPEG, and a text file declared as a picture: refused on confirm, the upload deleted.
    for data in (photo(fmt="PNG"), b"<svg onload=alert(1)>" * 10):
        res = client.post("/users/u1/avatar/confirm", json={"upload_id": upload(client, data)}, headers=auth("u1"))
        assert res.status_code == 415 and res.get_json()["code"] == "INVALID_IMAGE"
    # Declared small, sent big (S3 presigned PUTs don't limit size): checked on confirm.
    big = photo() + b"\0" * (MAX_BYTES + 10)
    res = client.post("/users/u1/avatar/confirm", json={"upload_id": upload(client, big, declared=1000)},
                      headers=auth("u1"))
    assert res.status_code == 413
    assert user.storage.files.count_documents({}) == 0
    assert user.profiles.find_one({"_id": "u1"}).get("avatar_key") is None


def test_decompression_bomb_is_rejected(app_ctx):
    out = io.BytesIO()
    Image.new("1", (10000, 10000)).save(out, "PNG")                 # tiny file, 100 megapixels
    assert len(out.getvalue()) < MAX_BYTES
    with pytest.raises(InvalidImage):
        process_image(out.getvalue(), "image/png")


def test_upload_id_is_bound_to_the_user_and_expires(client, user, monkeypatch):
    upload_id = upload(client, photo())
    res = client.post("/users/u2/avatar/confirm", json={"upload_id": upload_id}, headers=auth("u2"))
    assert res.status_code == 400 and res.get_json()["code"] == "UPLOAD_EXPIRED"
    assert client.post("/users/u1/avatar/confirm", json={"upload_id": "forged"}, headers=auth("u1")).status_code == 400
    assert client.post("/users/u2/avatar/upload-url", json={"content_type": "image/png", "size": 5},
                       headers=auth("u1")).status_code in (401, 403)            # someone else's account
    later = time.time() + 3600
    monkeypatch.setattr("storage.avatars.time.time", lambda: later)
    res = client.post("/users/u1/avatar/confirm", json={"upload_id": upload_id}, headers=auth("u1"))
    assert res.status_code == 400


def test_replacing_deletes_the_old_picture_and_delete_resets(client, user):
    client.post("/users/u1/avatar/confirm", json={"upload_id": upload(client, photo())}, headers=auth("u1"))
    first = user.profiles.find_one({"_id": "u1"})["avatar_key"]
    client.post("/users/u1/avatar/confirm", json={"upload_id": upload(client, photo(fmt="PNG"), "image/png")},
                headers=auth("u1"))
    second = user.profiles.find_one({"_id": "u1"})["avatar_key"]
    store = get_storage(client.application)
    with client.application.app_context():
        assert second != first and store.head(first) is None and store.head(second) is not None
    assert client.delete("/users/u1/avatar", headers=auth("u1")).status_code == 204
    with client.application.app_context():
        assert store.head(second) is None
    assert user.profiles.find_one({"_id": "u1"}).get("avatar_key") is None
    assert client.get("/users/u1/profile", headers=auth("u1")).get_json()["avatar_url"] is None


def test_urls_are_stable_within_the_hour_and_expire(client, user, monkeypatch):
    client.post("/users/u1/avatar/confirm", json={"upload_id": upload(client, photo())}, headers=auth("u1"))
    key = user.profiles.find_one({"_id": "u1"})["avatar_key"]
    with client.application.app_context():
        hour = (int(time.time()) // 3600) * 3600
        assert avatar_url(key, now=hour + 1) == avatar_url(key, now=hour + 3500)
        assert avatar_url(key, now=hour + 1) != avatar_url(key, now=hour + 3700)
        url = avatar_url(key)
    assert client.get(path(url)).status_code == 200
    later = time.time() + 3 * 3600
    monkeypatch.setattr("storage.avatars.time.time", lambda: later)
    assert client.get(path(url)).status_code == 404
    assert client.get("/api/v1/avatars/not-a-token").status_code == 404


def test_avatar_appears_in_the_signed_in_user_payload(client, user):
    from auth.auth_controller import session_response
    client.post("/users/u1/avatar/confirm", json={"upload_id": upload(client, photo())}, headers=auth("u1"))
    with client.application.test_request_context():
        me = json.loads(session_response(user.users.find_one({"_id": "u1"})))
    assert me["avatar_url"].startswith("http")
