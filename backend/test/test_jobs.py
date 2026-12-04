"""Background jobs framework (plans/11 I-12.08)."""
import fakeredis
import pytest
from dramatiq import Worker
from dramatiq.brokers.stub import StubBroker

from conftest import APP
from jobs import runtime as broker_module
from jobs import enqueue, job, scheduler

CALLS = []


@job(queue="test", max_retries=2, min_backoff_ms=1, max_backoff_ms=2)
def record_call(value):
    from db.connection import get_db
    CALLS.append(value)
    get_db().job_test.insert_one({"value": value})


@job(queue="test")
def periodic_probe():
    CALLS.append("tick")


ATTEMPTS = {"n": 0}


@job(queue="test", max_retries=3, min_backoff_ms=1, max_backoff_ms=2)
def flaky():
    ATTEMPTS["n"] += 1
    if ATTEMPTS["n"] < 3:
        raise RuntimeError("transient")


@job(queue="test", max_retries=1, min_backoff_ms=1, max_backoff_ms=2)
def always_fails():
    raise RuntimeError("permanent")


@pytest.fixture
def stub(db):
    broker = broker_module.broker
    assert isinstance(broker, StubBroker)          # no REDIS_URL in tests
    broker_module.set_app(APP)
    broker.flush_all()
    CALLS.clear()
    ATTEMPTS["n"] = 0
    worker = Worker(broker, worker_timeout=50)
    worker.start()
    yield broker
    worker.stop()
    broker.flush_all()


def test_job_runs_in_app_context(stub, db):
    enqueue(record_call, "hello")
    stub.join("test")
    assert CALLS == ["hello"]
    assert db.job_test.count_documents({"value": "hello"}) == 1


def test_idempotency_key_skips_completed_runs(stub, db):
    enqueue(record_call, "a", idempotency_key="k1")
    stub.join("test")
    enqueue(record_call, "a", idempotency_key="k1")    # e.g. redelivered after a crash
    enqueue(record_call, "b", idempotency_key="k2")
    stub.join("test")
    assert CALLS == ["a", "b"]
    assert db.job_runs.find_one({"_id": "record_call:k1"})["status"] == "done"


def test_retries_with_backoff_until_success(stub):
    enqueue(flaky)
    stub.join("test")
    assert ATTEMPTS["n"] == 3


def test_dead_letter_after_max_retries(stub):
    enqueue(always_fails)
    stub.join("test", fail_fast=False)
    assert len(stub.dead_letters_by_queue["test"]) == 1


def test_enqueue_sets_correlation_id(stub):
    message = enqueue(record_call, "x", correlation_id="req-123")
    assert message.options["correlation_id"] == "req-123"
    assert enqueue(record_call, "y").options["correlation_id"]   # generated when absent
    stub.join("test")


def test_enqueue_uses_request_id_when_in_request(stub):
    import flask
    with APP.test_request_context("/"):
        flask.g.request_id = "rid-9"
        assert enqueue(record_call, "z").options["correlation_id"] == "rid-9"
    stub.join("test")


def test_scheduler_tick_lock_prevents_double_enqueue(stub):
    redis_client = fakeredis.FakeRedis()
    assert scheduler.tick(periodic_probe, "20261125T1000", redis_client) is True
    assert scheduler.tick(periodic_probe, "20261125T1000", redis_client) is False   # 2nd replica
    assert scheduler.tick(periodic_probe, "20261125T1005", redis_client) is True
    stub.join("test")
    assert len(CALLS) == 2          # one run per tick, the duplicate tick never enqueued


def test_build_scheduler_registers_periodic_jobs():
    sched = scheduler.build_scheduler()
    assert {j.id for j in sched.get_jobs()} == {a.actor_name for a, _ in scheduler.PERIODIC_JOBS}


def test_worker_heartbeat_job(stub, db):
    from jobs import maintenance
    enqueue(maintenance.worker_heartbeat)
    stub.join("default")
    assert db.worker_heartbeats.count_documents({}) == 1


def test_build_broker_with_redis_url():
    from dramatiq.brokers.redis import RedisBroker
    broker = broker_module.build_broker("redis://localhost:1/0")
    assert isinstance(broker, RedisBroker)
    names = [m.__class__.__name__ for m in broker.middleware]
    assert "AppContextMiddleware" in names and "JobLogMiddleware" in names


def test_registry_imports():
    import jobs.registry  # noqa: F401
    assert "worker_heartbeat" in jobs.runtime.broker.actors


def test_purge_archived_job_runs_daily(stub, db):
    import datetime
    from jobs import archive
    assert (archive.purge_archived, {"hour": 3, "minute": 30}) in scheduler.PERIODIC_JOBS
    db.values.insert_one({"_id": "old", "user_id": "u1", "archived_at": datetime.datetime(2000, 1, 1)})
    enqueue(archive.purge_archived)
    stub.join("default")
    assert db.values.count_documents({}) == 0


def test_registry_imports_every_module_that_defines_a_job():
    """The worker only knows actors imported by jobs/registry.py; a module the scheduler or the API enqueues from but
    the registry misses sends every message to the dead-letter queue (found 2026-12-04: jobs.matching)."""
    import ast
    import pathlib
    src = pathlib.Path(__file__).resolve().parent.parent / "src"
    defining = {".".join(p.relative_to(src).with_suffix("").parts) for p in src.rglob("*.py")
                if "__pycache__" not in p.parts and "\n@job(" in p.read_text(encoding="utf-8")}
    tree = ast.parse((src / "jobs" / "registry.py").read_text(encoding="utf-8"))
    imported = {f"{node.module}.{alias.name}" for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)
                for alias in node.names}
    assert defining and defining <= imported, sorted(defining - imported)
