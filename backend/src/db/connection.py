"""MongoDB access (BE-17).

One client per Flask app, cached in `app.extensions`, created lazily on first
use. Indexes come from migrations; see `prepare_database`.
"""
import logging

from flask import current_app
from pymongo import MongoClient

from db.indexes import verify_indexes

log = logging.getLogger(__name__)

EXTENSION_KEY = "coresync_mongo"


def prepare_database(app, db):
    """Dev mode: apply pending migrations automatically. Otherwise only verify indexes;
    migrations run as a separate step (`python -m migrations upgrade`, I-12.06/07)."""
    if app.config.get("dev_mode"):
        try:
            from migrations import MigrationRunner
            applied = MigrationRunner(db, wait_seconds=30).upgrade()
            if applied:
                log.info("Dev mode: applied migrations %s", ", ".join(applied))
        except Exception as exc:
            log.error("Dev mode: could not apply migrations: %s", exc)
    verify_indexes(db)


def get_db(app=None):
    app = app or current_app._get_current_object()
    db = app.extensions.get(EXTENSION_KEY)
    if db is None:
        # Never log the config here, it contains secrets (BE-22).
        extra = {}
        if app.config.get("metrics_enabled"):         # OB-05: driver events → command and pool metrics
            from db.observability import listeners
            extra["event_listeners"] = listeners()
        # BR-02: a hung server or network can't hold a request or a job forever (connect 5 s, any read/write 60 s).
        client = MongoClient(app.config["mongo_uri"],
                             serverSelectionTimeoutMS=int(app.config.get("mongo_timeout_ms", 5000)),
                             connectTimeoutMS=5000,
                             socketTimeoutMS=int(app.config.get("mongo_socket_timeout_ms") or 60000), **extra)
        db = app.extensions[EXTENSION_KEY] = client.get_database(app.config["database_name"])
        prepare_database(app, db)
    return db


def set_db(app, db):
    """Inject a database (tests, scripts)."""
    app.extensions[EXTENSION_KEY] = db
