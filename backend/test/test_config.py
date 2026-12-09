"""BE-22: configuration from the environment, secret validation, debugger guard."""
import logging
import runpy

import flask
import pytest

import config
from config import ConfigError, load_config

STRONG = "x" * 40
PROD = {"SECRET_KEY": STRONG, "DEV_MODE": "false"}


def test_defaults_come_from_config_json_and_env_overrides():
    cfg = load_config({**PROD, "MONGO_URI": "mongodb://db:27017", "DATABASE_NAME": "prod"})
    assert cfg["mongo_uri"] == "mongodb://db:27017"
    assert cfg["database_name"] == "prod"
    assert cfg["google_client_id"].endswith(".apps.googleusercontent.com")
    assert cfg["secret_key"] == STRONG
    assert cfg["dev_mode"] is False and cfg["debug"] is False


def test_committed_config_contains_no_secrets():
    import json
    with open(config.DEFAULTS_FILE) as fh:
        committed = json.load(fh)
    assert not {"secret_key", "recaptcha_secret_key", "recaptcha_site_key", "google_client_secret"} & set(committed)
    assert committed["dev_mode"] is False


@pytest.mark.parametrize("missing", ["SECRET_KEY"])
def test_production_requires_secrets(missing):
    env = {k: v for k, v in PROD.items() if k != missing}
    with pytest.raises(ConfigError):
        load_config(env)


def test_production_rejects_short_secret_key():
    with pytest.raises(ConfigError, match="at least 32"):
        load_config({**PROD, "SECRET_KEY": "short"})


@pytest.mark.parametrize("key, var", [("secret_key", "SECRET_KEY")])
@pytest.mark.parametrize("leaked", sorted(config.LEAKED_SECRETS))
def test_production_rejects_leaked_values(key, var, leaked):
    with pytest.raises(ConfigError, match="committed"):
        load_config({**PROD, var: leaked})


def test_dev_mode_generates_ephemeral_secret_and_warns(caplog):
    with caplog.at_level(logging.WARNING):
        cfg = load_config({"DEV_MODE": "true"})
    assert len(cfg["secret_key"]) >= 32
    assert load_config({"DEV_MODE": "true"})["secret_key"] != cfg["secret_key"]
    assert "ephemeral" in caplog.text


def test_dev_mode_only_warns_about_leaked_values(caplog):
    with caplog.at_level(logging.WARNING):
        load_config({"DEV_MODE": "true", "SECRET_KEY": "1234567890"})
    assert "leaked" in caplog.text


@pytest.mark.parametrize("raw, expected", [("1", True), ("true", True), ("Yes", True), ("0", False), ("false", False), ("", False)])
def test_bool_parsing(raw, expected):
    env = {"DEV_MODE": "true", "FLASK_DEBUG": raw} if raw else {"DEV_MODE": "true"}
    assert load_config(env)["debug"] is expected


def test_debug_requires_dev_mode():
    with pytest.raises(ConfigError, match="DEV_MODE"):
        load_config({**PROD, "FLASK_DEBUG": "true"})


def test_env_file_loader_does_not_override_environment(tmp_path, monkeypatch):
    env_file = tmp_path / ".env"
    env_file.write_text('# comment\nexport CORESYNC_A="from-file"\nCORESYNC_B=from-file\nnot a pair\n\n')
    monkeypatch.setenv("CORESYNC_B", "from-env")
    monkeypatch.delenv("CORESYNC_A", raising=False)
    config.load_env_file(str(env_file))
    import os
    assert os.environ["CORESYNC_A"] == "from-file"
    assert os.environ["CORESYNC_B"] == "from-env"


def test_env_file_missing_is_ignored():
    config.load_env_file("/definitely/not/here")
    config.load_env_file(None)


def test_load_config_reads_env_file_when_environ_not_given(tmp_path, monkeypatch):
    env_file = tmp_path / ".env"
    env_file.write_text(f"SECRET_KEY={STRONG}\nDATABASE_NAME=from_env_file\n")
    for var in ("SECRET_KEY", "DATABASE_NAME", "DEV_MODE"):
        monkeypatch.delenv(var, raising=False)
    cfg = load_config(env_file=str(env_file))
    assert cfg["database_name"] == "from_env_file"


def _run_main(monkeypatch, conftest_src, **env):
    started = {}
    monkeypatch.setattr(flask.Flask, "run", lambda self, **kw: started.update(kw))
    for key, value in env.items():
        monkeypatch.setenv(key, value)
    runpy.run_path(f"{conftest_src}/main.py", run_name="__main__")
    return started


def test_main_defaults_to_loopback_without_debug(monkeypatch):
    from conftest import SRC
    started = _run_main(monkeypatch, SRC)
    assert started == {"host": "127.0.0.1", "port": 8000, "debug": False}


def test_main_refuses_debugger_on_public_host(monkeypatch):
    from conftest import SRC
    with pytest.raises(ConfigError, match="non-loopback"):
        _run_main(monkeypatch, SRC, DEV_MODE="true", FLASK_DEBUG="true", HOST="0.0.0.0")


def test_main_allows_debugger_on_loopback_in_dev(monkeypatch):
    from conftest import SRC
    started = _run_main(monkeypatch, SRC, DEV_MODE="true", FLASK_DEBUG="true", PORT="9000")
    assert started == {"host": "127.0.0.1", "port": 9000, "debug": True}


def test_previous_webhook_key_is_validated():
    """SF-025: the rotation key gets the same checks as the current one."""
    with pytest.raises(ConfigError, match="WEBHOOK_ENCRYPTION_KEY_PREVIOUS"):
        load_config({**PROD, "WEBHOOK_ENCRYPTION_KEY_PREVIOUS": "short"})
    assert load_config({**PROD, "WEBHOOK_ENCRYPTION_KEY_PREVIOUS": "p" * 40})["webhook_encryption_key_previous"] == "p" * 40
