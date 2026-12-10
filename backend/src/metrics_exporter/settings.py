"""Exporter settings from the environment (OB-12). The exporter doesn't load the API's config: it needs no
SECRET_KEY and has its own, read-only database user.

| Variable | Default | Meaning |
|----------|---------|---------|
| `DEV_MODE` | false | local stack: no bearer token needed, committed local password allowed |
| `METRICS_TOKEN` | — | bearer token for `GET /metrics`; required (≥ 16 characters) outside dev mode, same as the API |
| `METRICS_EXPORTER_HOST` / `METRICS_EXPORTER_PORT` | 0.0.0.0 / 9192 | listen address (internal network only, never published) |
| `METRICS_EXPORTER_CACHE_SECONDS` | 60 | how long query results are reused |
| `MONGO_METRICS_URI` | mongodb://mongo:27017/?authSource=admin | server address, **without** credentials |
| `MONGO_METRICS_USERNAME` | coresync_metrics | the read-only user created by mongo/initdb/30-metrics-user.js |
| `MONGO_METRICS_PASSWORD_FILE` | — | file holding the password (a compose/Docker secret); wins over the variable below |
| `MONGO_METRICS_PASSWORD` | — | the password itself (local stack) |
| `DATABASE_NAME` | coresync | application database |
"""
import os
from dataclasses import dataclass

LOCAL_PASSWORD = "local-mongo-metrics-change-me"     # committed in docker-compose.yml; refused outside dev mode
MIN_TOKEN_LENGTH = 16


class SettingsError(RuntimeError):
    pass


def _bool(value):
    return str(value or "").strip().lower() in ("1", "true", "yes", "on")


@dataclass(frozen=True)
class Settings:
    dev_mode: bool
    token: str
    host: str
    port: int
    cache_seconds: int
    mongo_uri: str
    username: str
    password: str
    database: str


def load(environ=os.environ):
    password = environ.get("MONGO_METRICS_PASSWORD", "")
    path = environ.get("MONGO_METRICS_PASSWORD_FILE")
    if path:
        with open(path, encoding="utf-8") as fh:
            password = fh.read().strip()
    settings = Settings(
        dev_mode=_bool(environ.get("DEV_MODE")),
        token=environ.get("METRICS_TOKEN", "").strip(),
        host=environ.get("METRICS_EXPORTER_HOST", "0.0.0.0"),
        port=int(environ.get("METRICS_EXPORTER_PORT", "9192")),
        cache_seconds=int(environ.get("METRICS_EXPORTER_CACHE_SECONDS", "60")),
        mongo_uri=environ.get("MONGO_METRICS_URI", "mongodb://mongo:27017/?authSource=admin"),
        username=environ.get("MONGO_METRICS_USERNAME", "coresync_metrics"),
        password=password,
        database=environ.get("DATABASE_NAME", "coresync"),
    )
    validate(settings)
    return settings


def validate(settings):
    if "@" in settings.mongo_uri.split("?")[0]:
        raise SettingsError("MONGO_METRICS_URI must not carry credentials: use MONGO_METRICS_USERNAME and "
                            "MONGO_METRICS_PASSWORD_FILE")
    if settings.dev_mode:
        return
    if len(settings.token) < MIN_TOKEN_LENGTH:
        raise SettingsError("outside dev mode the exporter requires METRICS_TOKEN (>= 16 characters)")
    if not settings.password or settings.password == LOCAL_PASSWORD:
        raise SettingsError("outside dev mode set a real MONGO_METRICS_PASSWORD_FILE (not the committed local password)")
