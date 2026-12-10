"""Gunicorn hooks (loaded automatically from the working directory, /app/src in the image).

Metrics (I-12.13): with PROMETHEUS_MULTIPROC_DIR set, every worker writes its samples there; the directory
must start empty and a dead worker's live gauges must be dropped.
OB-03: the master publishes how many requests it can run at once (`coresync_gunicorn_workers`) and a worker killed
after a timeout is counted (`coresync_gunicorn_worker_aborts_total`): neither shows up as a 5xx in the Flask metrics.
"""
import os
import shutil


def _service(server):
    app_uri = str(getattr(getattr(server, "app", None), "app_uri", "") or "")
    return "events" if app_uri.startswith("events_app") else "api"


def on_starting(server):
    path = os.environ.get("PROMETHEUS_MULTIPROC_DIR")
    if path:
        shutil.rmtree(path, ignore_errors=True)
        os.makedirs(path, exist_ok=True)


def when_ready(server):
    if os.environ.get("PROMETHEUS_MULTIPROC_DIR"):
        import metrics
        cfg = server.cfg
        service = _service(server)
        metrics.bind(service=service)
        connections = cfg.worker_connections if "gevent" in str(cfg.worker_class_str) else cfg.threads
        metrics.set_gauge("gunicorn_workers", cfg.workers * connections, service=service)


def worker_abort(worker):
    if os.environ.get("PROMETHEUS_MULTIPROC_DIR"):
        import metrics
        metrics.count("gunicorn_worker_aborts_total")


def child_exit(server, worker):
    if os.environ.get("PROMETHEUS_MULTIPROC_DIR"):
        from prometheus_flask_exporter.multiprocess import GunicornInternalPrometheusMetrics
        GunicornInternalPrometheusMetrics.mark_process_dead_on_child_exit(worker.pid)
