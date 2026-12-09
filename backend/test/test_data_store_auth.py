"""B-028: MongoDB and Redis require credentials in the compose stack; production refuses the committed local ones."""
import logging
import pathlib

import pytest
import yaml

import config
from config import ConfigError, load_config

ROOT = pathlib.Path(__file__).resolve().parents[2]
PROD = {"SECRET_KEY": "x" * 40, "DEV_MODE": "false"}
COMPOSE_MONGO = "mongodb://coresync:local-mongo-app-change-me@mongo:27017/?authSource=admin"
COMPOSE_REDIS = "redis://:local-redis-change-me@redis:6379/0"


@pytest.mark.parametrize("env", [{"MONGO_URI": COMPOSE_MONGO}, {"REDIS_URL": COMPOSE_REDIS},
                                 {"MONGO_URI": "mongodb://root:local-mongo-root-change-me@db:27017/?authSource=admin"}])
def test_production_refuses_the_local_compose_passwords(env):
    with pytest.raises(ConfigError, match="local docker-compose password"):
        load_config({**PROD, **env})


def test_dev_mode_accepts_the_compose_stack():
    cfg = load_config({"DEV_MODE": "true", "MONGO_URI": COMPOSE_MONGO, "REDIS_URL": COMPOSE_REDIS})
    assert cfg["mongo_uri"] == COMPOSE_MONGO


def test_production_warns_about_stores_without_credentials(caplog):
    with caplog.at_level(logging.WARNING):
        load_config({**PROD, "MONGO_URI": "mongodb://db:27017", "REDIS_URL": "redis://cache:6379/0"})
    assert "MONGO_URI has no credentials" in caplog.text and "REDIS_URL has no password" in caplog.text


def test_production_with_real_credentials_is_quiet(caplog):
    with caplog.at_level(logging.WARNING):
        load_config({**PROD, "MONGO_URI": "mongodb://app:s3cr3t@db:27017/?authSource=admin&tls=true",
                     "REDIS_URL": "rediss://:s3cr3t@cache:6380/0"})
    assert "B-028" not in caplog.text


def _compose():
    return yaml.safe_load((ROOT / "docker-compose.yml").read_text())


def test_compose_services_connect_with_credentials():
    compose = _compose()
    env = compose["x-api-env"]
    assert "@mongo:27017" in env["MONGO_URI"] and "authSource=admin" in env["MONGO_URI"]
    assert "@redis:6379" in env["REDIS_URL"]
    for password in config.LOCAL_STORE_PASSWORDS:   # the committed defaults are exactly the ones production refuses
        assert password in (ROOT / "docker-compose.yml").read_text()


def test_compose_mongo_and_redis_require_auth():
    services = _compose()["services"]
    mongo, redis = services["mongo"], services["redis"]
    assert mongo["environment"]["MONGO_INITDB_ROOT_USERNAME"] and mongo["environment"]["MONGO_INITDB_ROOT_PASSWORD"]
    assert any(v.startswith("./mongo/initdb:/docker-entrypoint-initdb.d") for v in mongo["volumes"] if isinstance(v, str))
    assert "--requirepass" in " ".join(redis["command"]) and redis["environment"]["REDISCLI_AUTH"]


def test_app_user_is_least_privilege():
    script = (ROOT / "mongo/initdb/10-app-user.js").read_text()
    assert '{ role: "readWrite", db: database }' in script
    assert "root" not in script.replace("as the root user", "")


@pytest.mark.parametrize("overlay", ["scripts/load/docker-compose.k6.yml", "scripts/load/docker-compose.sse-load.yml"])
def test_load_overlays_use_credentials(overlay):
    text = (ROOT / overlay).read_text()
    assert "mongodb://mongo:27017" not in text and "redis://redis:6379" not in text


COMPOSE_SECRET_KEY, COMPOSE_S3_SECRET = config.LOCAL_DEV_SECRETS


@pytest.mark.parametrize("var, value", [("SECRET_KEY", COMPOSE_SECRET_KEY), ("SECRET_KEY_PREVIOUS", COMPOSE_SECRET_KEY),
                                        ("CHAT_ENCRYPTION_KEY", COMPOSE_SECRET_KEY), ("STORAGE_SECRET_KEY", COMPOSE_S3_SECRET)])
def test_production_refuses_the_local_compose_secrets(var, value):
    """SF-024: the SECRET_KEY / S3 secret committed in docker-compose.yml are refused outside dev mode."""
    with pytest.raises(ConfigError, match="local docker-compose value"):
        load_config({**PROD, "MONGO_URI": "mongodb://app:s3cr3t@db:27017/", var: value})


def test_dev_mode_accepts_the_compose_secrets():
    cfg = load_config({"DEV_MODE": "true", "SECRET_KEY": config.LOCAL_DEV_SECRETS[0],
                       "STORAGE_SECRET_KEY": config.LOCAL_DEV_SECRETS[1]})
    assert cfg["secret_key"] == config.LOCAL_DEV_SECRETS[0]


def test_local_dev_secrets_match_the_compose_files():
    text = (ROOT / "docker-compose.yml").read_text()
    for value in config.LOCAL_DEV_SECRETS:
        assert value in text
