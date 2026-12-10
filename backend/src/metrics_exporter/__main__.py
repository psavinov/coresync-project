"""`python -m metrics_exporter`: connect with the read-only user and serve /metrics until stopped."""
import logging
import sys

from metrics_exporter import settings as exporter_settings


def connect(settings):
    from pymongo import MongoClient, ReadPreference
    credentials = {"username": settings.username, "password": settings.password} if settings.password else {}
    client = MongoClient(settings.mongo_uri, appname="coresync-metrics-exporter", connect=False,
                         serverSelectionTimeoutMS=5000, read_preference=ReadPreference.SECONDARY_PREFERRED,
                         **credentials)
    return client[settings.database]


def build(settings, db=None):
    from prometheus_client import CollectorRegistry
    from metrics_exporter.collectors import BusinessCollector
    from metrics_exporter.server import make_app
    registry = CollectorRegistry(auto_describe=False)
    registry.register(BusinessCollector(db if db is not None else connect(settings), cache_seconds=settings.cache_seconds))
    return make_app(registry, "" if settings.dev_mode else settings.token)


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    try:
        settings = exporter_settings.load()
    except (exporter_settings.SettingsError, OSError, ValueError) as exc:
        logging.getLogger("metrics_exporter").error("metrics_exporter: %s", exc)
        return 2
    from metrics_exporter.server import serve
    server = serve(build(settings), settings.host, settings.port)
    logging.getLogger("metrics_exporter").info("metrics_exporter: serving :%s (database %s, user %s)",
                                               settings.port, settings.database, settings.username)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
