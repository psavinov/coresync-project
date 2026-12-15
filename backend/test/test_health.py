"""Health probes (plans/11 I-12.04)."""
from controller import health_controller
from helpers import body


def test_live_needs_no_dependencies(client):
    resp = client.get("/health/live")
    assert resp.status_code == 200
    assert body(resp) == {"status": "ok", "version": "dev"}


def test_ready_ok_when_mongo_answers(client, db):
    from migrations import MigrationRunner
    MigrationRunner(db).upgrade()
    resp = client.get("/health/ready")
    assert resp.status_code == 200
    assert body(resp) == {"status": "ok", "checks": {"mongo": "ok", "redis": "skipped", "migrations": "ok"}}


def test_ready_503_when_a_check_fails(client, monkeypatch):
    def broken():
        raise RuntimeError("connection refused: secret details")

    monkeypatch.setitem(health_controller.READINESS_CHECKS, "mongo", broken)
    resp = client.get("/health/ready")
    assert resp.status_code == 503
    assert body(resp)["checks"]["mongo"] == "error" and body(resp)["status"] == "error"
    assert "secret" not in resp.get_data(as_text=True)


def test_ready_reports_skipped_checks(client, db, monkeypatch):
    from migrations import MigrationRunner
    MigrationRunner(db).upgrade()
    monkeypatch.setitem(health_controller.READINESS_CHECKS, "redis", lambda: "skipped")
    resp = client.get("/health/ready")
    assert resp.status_code == 200
    assert body(resp)["checks"]["redis"] == "skipped"


def test_ready_checks_redis_when_configured(client, app, db):
    import fakeredis
    from util.redis_client import set_redis
    set_redis(app, fakeredis.FakeRedis())
    try:
        assert body(client.get("/health/ready"))["checks"]["redis"] == "ok"
    finally:
        set_redis(app, None)


def test_ready_redis_skipped_without_url(client):
    assert body(client.get("/health/ready"))["checks"]["redis"] == "skipped"


def test_ready_503_while_migrations_pending(client, db, monkeypatch):
    from migrations import runner

    class Fake:
        version = "9999_pending"

    monkeypatch.setattr(runner, "discover", lambda *a, **k: [Fake()])
    resp = client.get("/health/ready")
    assert resp.status_code == 503
    assert body(resp)["checks"]["migrations"] == "error"


def test_version_names_the_running_build(client, app):
    """BR-04: a tester's report and a deploy can be matched to the running build."""
    assert body(client.get("/version")) == {"version": "dev"}
    app.config["app_version"] = "2026.12.15-1"
    assert body(client.get("/version")) == {"version": "2026.12.15-1"}
    assert body(client.get("/health/live"))["version"] == "2026.12.15-1"
