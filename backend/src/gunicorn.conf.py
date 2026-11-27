"""Gunicorn hooks (loaded automatically from the working directory, /app/src in the image).

Metrics (I-12.13): with PROMETHEUS_MULTIPROC_DIR set, every worker writes its samples there; the directory
must start empty and a dead worker's live gauges must be dropped.
"""
import os
import shutil


def on_starting(server):
    path = os.environ.get("PROMETHEUS_MULTIPROC_DIR")
    if path:
        shutil.rmtree(path, ignore_errors=True)
        os.makedirs(path, exist_ok=True)


def child_exit(server, worker):
    if os.environ.get("PROMETHEUS_MULTIPROC_DIR"):
        from prometheus_flask_exporter.multiprocess import GunicornInternalPrometheusMetrics
        GunicornInternalPrometheusMetrics.mark_process_dead_on_child_exit(worker.pid)
