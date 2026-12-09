"""Object storage (I-05.11): one contract, both backends; the backend is configuration only."""
import os
import time
from urllib.parse import urlparse

import pytest

import storage
from config import ConfigError, load_config
from storage import StorageError, StoredObject, check_key, get_storage, make_storage
from storage.gridfs_backend import GridFSStorage, make_token, read_token

PNG = b"\x89PNG\r\n\x1a\n" + b"\x01" * 100


@pytest.fixture
def gridfs_store(app, db, monkeypatch):
    monkeypatch.setitem(app.config, "storage_backend", "gridfs")
    monkeypatch.setitem(app.config, "api_base_url", "http://api.test")
    app.extensions.pop(storage.EXTENSION_KEY, None)
    with app.test_request_context("/"):
        yield get_storage()
    app.extensions.pop(storage.EXTENSION_KEY, None)


@pytest.fixture
def s3_store(app):
    moto = pytest.importorskip("moto")
    config = {"storage_backend": "s3", "storage_bucket": "coresync-test", "storage_region": "us-east-1",
              "storage_access_key": "test", "storage_secret_key": "test", "storage_create_bucket": True}
    with moto.mock_aws():
        yield make_storage(config)


def contract(store):
    """What every backend must do."""
    assert store.head("avatars/u1/a.png") is None and store.get("avatars/u1/a.png") is None
    assert store.put("avatars/u1/a.png", PNG, "image/png") == StoredObject("avatars/u1/a.png", "image/png", len(PNG))
    assert store.head("avatars/u1/a.png") == StoredObject("avatars/u1/a.png", "image/png", len(PNG))
    got = store.get("avatars/u1/a.png")
    assert (got.data, got.content_type, got.size) == (PNG, "image/png", len(PNG))
    store.put("avatars/u1/a.png", b"v2", "image/webp")                   # replaces
    assert store.get("avatars/u1/a.png").data == b"v2" and store.head("avatars/u1/a.png").content_type == "image/webp"
    store.delete("avatars/u1/a.png")
    store.delete("avatars/u1/a.png")                                      # idempotent
    assert store.get("avatars/u1/a.png") is None
    signed = store.presigned_put("avatars/u1/b.png", "image/png")
    assert signed["method"] == "PUT" and signed["headers"] == {"Content-Type": "image/png"} and signed["expires_in"] > 0
    assert store.presigned_get("avatars/u1/b.png").startswith("http")
    with pytest.raises(StorageError):
        store.put("../etc/passwd", b"x", "text/plain")


def test_gridfs_contract(gridfs_store):
    assert gridfs_store.name == "gridfs"
    contract(gridfs_store)


def test_s3_contract(s3_store):
    assert s3_store.name == "s3"
    contract(s3_store)
    url = s3_store.presigned_put("avatars/u1/c.png", "image/png")["url"]
    assert "X-Amz-Signature=" in url and "/coresync-test/avatars/u1/c.png" in url


def test_s3_presigned_put_signs_the_content_length(s3_store):
    """SF-020: with a declared size the PUT URL only accepts a body of exactly that length."""
    from urllib.parse import parse_qs, urlparse
    signed_headers = lambda url: parse_qs(urlparse(url).query)["X-Amz-SignedHeaders"][0].split(";")
    assert "content-length" in signed_headers(s3_store.presigned_put("avatars/u1/d.png", "image/png", size=1234)["url"])
    assert "content-length" not in signed_headers(s3_store.presigned_put("avatars/u1/d.png", "image/png")["url"])


def test_s3_presigns_with_the_public_endpoint():
    store = make_storage({"storage_backend": "s3", "storage_bucket": "b", "storage_endpoint": "http://s3:9000",
                          "storage_public_endpoint": "http://localhost:9000", "storage_access_key": "k",
                          "storage_secret_key": "s"})
    assert store.client.meta.endpoint_url == "http://s3:9000"
    assert store.presigned_get("x/y.png").startswith("http://localhost:9000/b/x/y.png?")


def test_backend_is_configuration_only(monkeypatch):
    env = {"SECRET_KEY": "x" * 48, "DEV_MODE": "true"}
    assert load_config({**env}, env_file="/nonexistent").get("storage_backend") is None     # default: gridfs
    assert isinstance(make_storage({}), GridFSStorage)
    with pytest.raises(ConfigError):
        load_config({**env, "STORAGE_BACKEND": "ftp"}, env_file="/nonexistent")
    with pytest.raises(ConfigError):
        load_config({**env, "STORAGE_BACKEND": "s3"}, env_file="/nonexistent")
    with pytest.raises(StorageError):
        make_storage({"storage_backend": "ftp"})


@pytest.mark.parametrize("key", ["", "/abs", "a/../b", "a//b", "Upper/x", "a b", "x" * 300, None])
def test_bad_keys(key):
    with pytest.raises(StorageError):
        check_key(key)


def test_gridfs_signed_urls_round_trip_through_the_api(client, gridfs_store):
    signed = gridfs_store.presigned_put("avatars/u1/up.png", "image/png")
    path = urlparse(signed["url"]).path
    assert signed["url"].startswith("http://api.test/api/v1/storage/")
    assert client.put(path, data=b"x", content_type="image/jpeg").status_code == 415      # signed type only
    assert client.put(path, data=PNG, content_type="image/png").status_code == 204
    assert gridfs_store.head("avatars/u1/up.png").size == len(PNG)

    get_path = urlparse(gridfs_store.presigned_get("avatars/u1/up.png")).path
    res = client.get(get_path)
    assert res.status_code == 200 and res.data == PNG and res.mimetype == "image/png"
    assert res.headers["X-Content-Type-Options"] == "nosniff"
    assert client.get(path).status_code == 404                     # a PUT token can't read
    assert client.put(get_path, data=PNG, content_type="image/png").status_code == 404    # nor a GET token write
    assert client.get("/api/v1/storage/forged").status_code == 404


def test_gridfs_tokens_expire_and_follow_key_rotation(app, gridfs_store, monkeypatch):
    token = make_token("a/b.png", "get", expires=60)
    assert read_token(token, "get")["k"] == "a/b.png"
    assert read_token(token, "get", now=time.time() + 61) is None
    old_secret = app.config["secret_key"]
    monkeypatch.setitem(app.config, "secret_key", "n" * 48)
    assert read_token(token, "get") is None
    monkeypatch.setitem(app.config, "secret_key_previous", old_secret)
    assert read_token(token, "get") is not None


def test_gridfs_upload_size_limit(client, gridfs_store, monkeypatch):
    from storage import controller
    monkeypatch.setattr(controller, "MAX_UPLOAD", 10)
    path = urlparse(gridfs_store.presigned_put("a/big.png", "image/png")["url"]).path
    assert client.put(path, data=b"x" * 11, content_type="image/png").status_code == 413


def test_storage_routes_are_off_with_s3(client, app, db, monkeypatch, s3_store):
    monkeypatch.setitem(app.extensions, storage.EXTENSION_KEY, s3_store)
    with app.test_request_context("/"):
        monkeypatch.setitem(app.config, "storage_backend", "gridfs")
        token = make_token("a/b.png", "get")
    assert client.get(f"/api/v1/storage/{token}").status_code == 404


@pytest.mark.skipif(not os.environ.get("STORAGE_TEST_ENDPOINT"),
                    reason="set STORAGE_TEST_ENDPOINT (+ _ACCESS_KEY/_SECRET_KEY) to run against a live S3 (RustFS)")
def test_live_s3():
    import requests
    store = make_storage({
        "storage_backend": "s3", "storage_bucket": "coresync-test", "storage_create_bucket": True,
        "storage_endpoint": os.environ["STORAGE_TEST_ENDPOINT"],
        "storage_access_key": os.environ.get("STORAGE_TEST_ACCESS_KEY", "coresync"),
        "storage_secret_key": os.environ.get("STORAGE_TEST_SECRET_KEY", "local-s3-secret-change-me")})
    contract(store)
    signed = store.presigned_put("live/p.png", "image/png")
    assert requests.put(signed["url"], data=PNG, headers=signed["headers"], timeout=10).status_code == 200
    assert requests.get(store.presigned_get("live/p.png"), timeout=10).content == PNG
    store.delete("live/p.png")
    prefix_contract(store)
    store.delete_prefix("u/u10/")


def prefix_contract(store):
    store.put("u/u1/avatar/a.png", PNG, "image/png")
    store.put("u/u1/avatar/b.png", PNG, "image/png")
    store.put("u/u10/avatar/c.png", PNG, "image/png")                  # another user sharing the "u1" text
    assert store.delete_prefix(storage.user_prefix("u1")) == 2
    assert store.get("u/u1/avatar/a.png") is None and store.get("u/u10/avatar/c.png") is not None
    with pytest.raises(StorageError):
        store.delete_prefix("")                                       # never "everything"


def test_gridfs_prefix_and_large_files(gridfs_store):
    from storage.gridfs_backend import CHUNK_SIZE
    prefix_contract(gridfs_store)
    big = os.urandom(CHUNK_SIZE * 2 + 17)
    gridfs_store.put("u/u2/export.zip", big, "application/zip")
    assert gridfs_store.get("u/u2/export.zip").data == big
    gridfs_store.put("u/u2/export.zip", b"", "application/zip")            # empty object, old chunks gone
    assert gridfs_store.get("u/u2/export.zip").data == b""


def test_s3_prefix(s3_store):
    prefix_contract(s3_store)


@pytest.mark.parametrize("uid", ["", "a/b", "x" * 65, None])
def test_user_prefix_rejects_odd_ids(uid):
    with pytest.raises(StorageError):
        storage.user_prefix(uid)


def test_account_erasure_removes_the_users_objects(client, db, gridfs_store):
    from conftest import auth, insert_user
    insert_user(db, user_id="gone1", email="gone@example.com")
    gridfs_store.put("u/gone1/avatar/a.png", PNG, "image/png")
    res = client.delete("/users/gone1", headers=auth("gone1"), json={"password": "secret123"})
    assert res.status_code in (200, 204)
    assert gridfs_store.get("u/gone1/avatar/a.png") is None
