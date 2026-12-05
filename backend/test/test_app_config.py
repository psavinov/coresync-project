"""`GET /api/v1/app-config` (I-15.11)."""
import pytest

import config as config_module
from app_factory import create_app
from helpers import body

SETTINGS = {
    "TESTING": True, "app_min_version_ios": "1.2.0", "app_latest_version_ios": "1.4.1",
    "app_min_version_android": "1.1.0", "app_latest_version_android": "1.4.0",
    "app_store_url_ios": "https://apps.apple.com/app/id1", "app_feature_hints": "social, calendar_feed,social",
}


@pytest.fixture
def configured():
    return create_app(SETTINGS).test_client()


def test_public_and_cacheable(configured):
    resp = configured.get("/api/v1/app-config")                        # no login
    assert resp.status_code == 200
    data = body(resp)
    assert data["api_version"] == "1"
    assert data["platforms"]["ios"] == {"min_supported_version": "1.2.0", "latest_version": "1.4.1",
                                        "store_url": "https://apps.apple.com/app/id1"}
    assert data["platforms"]["android"]["store_url"] is None
    assert data["features"] == ["calendar_feed", "social"]
    assert data["maintenance"] == {"message": None} and "update" not in data
    assert resp.headers["Cache-Control"] == "public, max-age=300"
    again = configured.get("/api/v1/app-config", headers={"If-None-Match": resp.headers["ETag"]})
    assert again.status_code == 304 and again.headers["ETag"] == resp.headers["ETag"]


@pytest.mark.parametrize("platform, version, update", [
    ("ios", "1.1.9", "required"), ("ios", "1.2.0", "recommended"), ("ios", "1.4.1", "none"),
    ("ios", "2.0.0", "none"), ("android", "1.0.0", "required"), ("android", "1.3.9", "recommended"),
])
def test_update_status_for_a_build(configured, platform, version, update):
    resp = configured.get(f"/api/v1/app-config?platform={platform}&version={version}")
    assert body(resp)["update"] == update


@pytest.mark.parametrize("query", ["platform=web&version=1.0.0", "platform=ios&version=banana", "platform=ios"])
def test_bad_queries(configured, query):
    resp = configured.get(f"/api/v1/app-config?{query}")
    assert resp.status_code == 400 and body(resp)["code"] == "BAD_REQUEST"


def test_unconfigured_versions_never_force_an_update(client):
    data = body(client.get("/api/v1/app-config?platform=android&version=0.1.0"))
    assert data["update"] == "none" and data["platforms"]["android"]["min_supported_version"] is None


@pytest.mark.parametrize("settings, message", [
    ({"app_min_version_ios": "one"}, "APP_MIN_VERSION_IOS is not a version"),
    ({"app_min_version_android": "2.0", "app_latest_version_android": "1.9"}, "is above APP_LATEST_VERSION_ANDROID"),
])
def test_bad_versions_fail_at_startup(settings, message):
    with pytest.raises(config_module.ConfigError, match=message):
        config_module._validate_app_versions(settings)
