"""Jobs and scheduler metrics (OB-04): what is counted, and that nothing user-specific becomes a label."""
from types import SimpleNamespace

import time

import fakeredis
import pytest
from prometheus_client import CollectorRegistry

import metrics
from app_factory import create_app


@pytest.fixture
def registry():
    registry = CollectorRegistry()
    metrics.bind(registry)
    yield registry
    metrics.unbind()


def value(registry, name, **labels):
    return registry.get_sample_value(name, labels) or 0


def metrics_app(**config):
    return create_app({"TESTING": True, "metrics_enabled": True, **config})


def scrape(client):
    return client.get("/metrics").get_data(as_text=True)

def test_queue_depth_reads_ready_delayed_and_dead_from_redis(registry):
    from jobs import observability
    client = fakeredis.FakeRedis()
    client.rpush("coresync:default", "m1", "m2", "m3")
    client.hset("coresync:email.DQ.msgs", "d1", "x")
    client.zadd("coresync:webhooks.XQ", {"dead1": 1, "dead2": 2})
    broker = SimpleNamespace(client=client, namespace="coresync")
    observability.sample(broker)
    assert value(registry, "coresync_jobs_queue_depth", queue="default", state="ready") == 3
    assert value(registry, "coresync_jobs_queue_depth", queue="email", state="delayed") == 1
    assert value(registry, "coresync_jobs_queue_depth", queue="webhooks", state="dead") == 2     # within one sample
    assert value(registry, "coresync_jobs_queue_depth", queue="analytics", state="ready") == 0


def test_periodic_job_success_is_recorded_and_exported_after_a_restart(registry):
    from jobs.observability import JobMetricsMiddleware, export_last_success
    client = fakeredis.FakeRedis()
    broker = SimpleNamespace(client=client)
    middleware = JobMetricsMiddleware()
    message = SimpleNamespace(actor_name="apply_retention")
    middleware.before_process_message(broker, message)
    middleware.after_process_message(broker, message, result=None, exception=None)
    assert value(registry, "coresync_job_last_success_timestamp_seconds", job="apply_retention") > 1e9
    failed = SimpleNamespace(actor_name="purge_archived")
    middleware.before_process_message(broker, failed)
    middleware.after_process_message(broker, failed, exception=RuntimeError("x"))
    assert registry.get_sample_value("coresync_job_last_success_timestamp_seconds", {"job": "purge_archived"}) is None
    other = SimpleNamespace(actor_name="send_templated_email")           # not periodic: no series per message
    middleware.before_process_message(broker, other)
    middleware.after_process_message(broker, other)
    assert registry.get_sample_value("coresync_job_last_success_timestamp_seconds",
                                     {"job": "send_templated_email"}) is None
    metrics.bind(CollectorRegistry())                                    # a restarted worker: empty registry
    export_last_success(client)
    assert metrics._state["registry"].get_sample_value(
        "coresync_job_last_success_timestamp_seconds", {"job": "apply_retention"}) > 1e9


def test_scheduler_tick_records_liveness_and_enqueue_failures(registry, monkeypatch):
    from jobs import maintenance, scheduler
    monkeypatch.setattr(scheduler, "enqueue", lambda *a, **k: None)
    assert scheduler.tick(maintenance.worker_heartbeat, "k1", fakeredis.FakeRedis()) is True
    assert value(registry, "coresync_scheduler_last_tick_timestamp_seconds") > 1e9
    client = fakeredis.FakeRedis()
    assert scheduler.tick(maintenance.worker_heartbeat, "k2", client) is True
    assert scheduler.tick(maintenance.worker_heartbeat, "k2", client) is False          # a peer won the lock: no failure
    assert value(registry, "coresync_scheduler_enqueue_failures_total") == 0

    def broken(*args, **kwargs):
        raise ConnectionError("redis down")

    monkeypatch.setattr(scheduler, "enqueue", broken)
    with pytest.raises(ConnectionError):
        scheduler.tick(maintenance.worker_heartbeat, "k3", None)
    assert value(registry, "coresync_scheduler_enqueue_failures_total") == 1

    class Down:
        def set(self, *args, **kwargs):
            raise ConnectionError("redis down")

    with pytest.raises(ConnectionError):
        scheduler.tick(maintenance.worker_heartbeat, "k4", Down())
    assert value(registry, "coresync_redis_errors_total", component="lock") == 1
    assert value(registry, "coresync_scheduler_enqueue_failures_total") == 2


def test_worker_heartbeat_job_sets_the_gauge(db, registry, app_ctx):
    from jobs import maintenance
    maintenance.worker_heartbeat.fn()
    assert value(registry, "coresync_worker_heartbeat_timestamp_seconds") > 1e9


def test_job_metrics_middleware_is_part_of_the_broker():
    from jobs.runtime import build_broker
    assert "JobMetricsMiddleware" in {type(m).__name__ for m in build_broker(None).middleware}




def test_sampler_thread_refreshes_the_gauges_and_survives_a_redis_error(registry):
    from jobs.observability import Sampler
    client = fakeredis.FakeRedis()
    client.rpush("coresync:default", "m1")
    broker = SimpleNamespace(client=client, namespace="coresync")
    sampler = Sampler(broker, interval=0.01)
    sampler.start()
    deadline = time.time() + 5
    while time.time() < deadline and value(registry, "coresync_jobs_queue_depth", queue="default", state="ready") != 1:
        time.sleep(0.01)
    assert value(registry, "coresync_jobs_queue_depth", queue="default", state="ready") == 1
    broker.client = SimpleNamespace(pipeline=lambda: (_ for _ in ()).throw(ConnectionError("down")))
    deadline = time.time() + 5
    while time.time() < deadline and value(registry, "coresync_redis_errors_total", component="broker") == 0:
        time.sleep(0.01)
    sampler.stop_event.set()
    sampler.join(2)
    assert value(registry, "coresync_redis_errors_total", component="broker") >= 1 and not sampler.is_alive()


def test_worker_boot_starts_the_sampler_only_with_metrics_and_a_redis_broker(monkeypatch, registry):
    from jobs.observability import JobMetricsMiddleware
    middleware = JobMetricsMiddleware()
    broker = SimpleNamespace(client=fakeredis.FakeRedis(), namespace="coresync")
    middleware.after_worker_boot(broker, None)
    assert not hasattr(middleware, "sampler")                      # METRICS_ENABLED is off
    monkeypatch.setenv("METRICS_ENABLED", "true")
    middleware.after_worker_boot(SimpleNamespace(namespace="coresync"), None)    # a stub broker has no client
    assert not hasattr(middleware, "sampler")
    middleware.after_worker_boot(broker, None)
    assert middleware.sampler.is_alive()
    middleware.before_worker_shutdown(broker, None)
    middleware.sampler.join(2)
    assert not middleware.sampler.is_alive()


def test_the_worker_binds_lazily_when_metrics_are_enabled_by_env(monkeypatch):
    metrics.unbind()
    monkeypatch.setenv("METRICS_ENABLED", "true")
    monkeypatch.setenv("METRICS_SERVICE", "worker")
    try:
        metrics.count("scheduler_enqueue_failures_total")
        assert metrics.registry().get_sample_value("coresync_scheduler_enqueue_failures_total") == 1
    finally:
        metrics.unbind()


def test_scheduler_serves_its_own_metrics_endpoint(registry):
    import urllib.request
    metrics.set_gauge("scheduler_last_tick_timestamp_seconds", 1_700_000_000)
    server, thread = metrics.serve(0, host="127.0.0.1")
    try:
        text = urllib.request.urlopen(f"http://127.0.0.1:{server.server_port}/metrics", timeout=5).read().decode()
        assert "coresync_scheduler_last_tick_timestamp_seconds 1.7e+09" in text
    finally:
        server.shutdown()
