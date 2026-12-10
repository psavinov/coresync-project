"""MongoDB metrics from the driver's own events (OB-05). No filters, values or query text are read: only the command
name, the collection name (from the closed `COLLECTIONS` list, else `other`), the duration and the error code class.

* `coresync_mongo_command_duration_seconds{command}`, `coresync_mongo_slow_commands_total{collection}` (> 100 ms),
  `coresync_mongo_command_errors_total{command,code_class}`
* pool: `coresync_mongo_pool_checkout_wait_seconds`, `…_checkout_failures_total{reason}`, `…_pool_checked_out`
  (pool exhaustion looks like latency, not like errors)

Slow-op source of truth: this listener (always on when metrics are on); the Mongo profiler stays off (OI note in the
OB-05 task).
"""
import threading

from pymongo import monitoring

import metrics

SLOW_SECONDS = 0.1
# Driver command → our command label. Everything else is `other`; connection/auth chatter is not counted at all.
COMMANDS = {"find": "find", "getMore": "find", "aggregate": "aggregate", "insert": "insert", "update": "update",
            "delete": "delete", "findAndModify": "findAndModify", "count": "count"}
IGNORED = frozenset({"hello", "isMaster", "ismaster", "ping", "saslStart", "saslContinue", "endSessions",
                     "buildInfo", "buildinfo", "hostInfo", "getnonce", "logout", "authenticate"})
TIMEOUT_CODES = frozenset({50, 89, 262, 6})
NOT_PRIMARY_CODES = frozenset({10107, 13435, 11602, 189, 91})
DUPLICATE_CODES = frozenset({11000, 11001, 12582})
NAMESPACE_COMMANDS = ("find", "aggregate", "insert", "update", "delete", "findAndModify", "count")


def code_class(failure):
    code = (failure or {}).get("code")
    if code in DUPLICATE_CODES:
        return "duplicate_key"
    if code in TIMEOUT_CODES:
        return "timeout"
    if code in NOT_PRIMARY_CODES:
        return "not_primary"
    return "other"


class CommandListener(monitoring.CommandListener):
    def __init__(self):
        self._collections = {}                       # request_id -> collection (only commands that carry one)
        self._lock = threading.Lock()

    def started(self, event):
        name = event.command_name
        if name in NAMESPACE_COMMANDS:
            collection = event.command.get(name)
            if isinstance(collection, str):
                with self._lock:
                    self._collections[event.request_id] = collection

    def _finish(self, event):
        with self._lock:
            collection = self._collections.pop(event.request_id, None)
        return COMMANDS.get(event.command_name, "other"), collection

    def succeeded(self, event):
        if event.command_name in IGNORED:
            return
        command, collection = self._finish(event)
        seconds = event.duration_micros / 1_000_000
        metrics.observe("mongo_command_duration_seconds", seconds, command=command)
        if seconds > SLOW_SECONDS:
            metrics.count("mongo_slow_commands_total", collection=collection or "other")

    def failed(self, event):
        if event.command_name in IGNORED:
            return
        command, _ = self._finish(event)
        metrics.observe("mongo_command_duration_seconds", event.duration_micros / 1_000_000, command=command)
        metrics.count("mongo_command_errors_total", command=command, code_class=code_class(event.failure))


class PoolListener(monitoring.ConnectionPoolListener):
    def _ignore(self, event):
        pass

    pool_created = pool_ready = pool_cleared = pool_closed = _ignore
    connection_created = connection_ready = connection_closed = connection_check_out_started = _ignore

    def connection_checked_out(self, event):
        metrics.add_gauge("mongo_pool_checked_out", 1)
        if event.duration is not None:
            metrics.observe("mongo_pool_checkout_wait_seconds", event.duration)

    def connection_checked_in(self, event):
        metrics.add_gauge("mongo_pool_checked_out", -1)

    def connection_check_out_failed(self, event):
        reason = "timeout" if event.reason == monitoring.ConnectionCheckOutFailedReason.TIMEOUT else "connection_error"
        metrics.count("mongo_pool_checkout_failures_total", reason=reason)
        if event.duration is not None:
            metrics.observe("mongo_pool_checkout_wait_seconds", event.duration)


def listeners():
    return [CommandListener(), PoolListener()]
