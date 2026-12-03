"""Queue inspection for the admin API (I-12.10): depth, dead letters, retry and discard. Not a job module.

Works with both brokers from jobs/runtime.py:

* Redis (production): keys as in Dramatiq's dispatch.lua under the `coresync` namespace: `<ns>:<queue>` (list of
  ids waiting), `<ns>:<queue>.msgs` (id → message), `<ns>:<queue>.DQ.msgs` (delayed, i.e. scheduled retries),
  `<ns>:<queue>.XQ` (dead letters, sorted by time) with `<ns>:<queue>.XQ.msgs`, and
  `<ns>:__acks__.<worker>.<queue>` (taken by a worker, in progress).
* Stub (tests, single-process dev): `broker.queues` and `broker.dead_letters_by_queue`.

A failed message is identified by its id inside the dead-letter queue (`redis_message_id` on Redis, `message_id`
on the stub). Retrying re-enqueues a copy with `retries` reset (a new id); discarding deletes it. Dramatiq itself
drops dead letters after 7 days.
"""
import datetime

from dramatiq import Message
from dramatiq.brokers.stub import StubBroker

ARGS_PREVIEW = 300
TRACEBACK_TAIL = 2000


def _base(name):
    return name[:-3] if name.endswith((".DQ", ".XQ")) else name


def _ms_to_dt(ms):
    if not ms:
        return None
    return datetime.datetime.fromtimestamp(int(ms) / 1000, datetime.timezone.utc).replace(tzinfo=None)


def describe(message, failed_id, queue, failed_at=None):
    options = message.options or {}
    preview = repr({"args": list(message.args), "kwargs": dict(message.kwargs)})
    return {"id": failed_id, "queue": queue, "actor": message.actor_name, "message_id": message.message_id,
            "enqueued_at": _ms_to_dt(message.message_timestamp), "failed_at": failed_at or
            _ms_to_dt(options.get("requeue_timestamp")), "retries": options.get("retries", 0),
            "correlation_id": options.get("correlation_id"),
            "arguments": preview[:ARGS_PREVIEW] + ("…" if len(preview) > ARGS_PREVIEW else ""),
            "traceback": (options.get("traceback") or "")[-TRACEBACK_TAIL:] or None}


def _fresh(message):
    """A copy to enqueue again: retry count, traceback and broker ids reset."""
    options = {k: v for k, v in (message.options or {}).items()
               if k not in ("retries", "traceback", "requeue_timestamp", "redis_message_id", "eta")}
    queue = _base(message.queue_name)
    return Message(queue_name=queue, actor_name=message.actor_name, args=message.args, kwargs=message.kwargs,
                   options=options)


class StubInspector:
    def __init__(self, broker):
        self.broker = broker

    def queue_names(self):
        return sorted({_base(q) for q in self.broker.queues} | set(self.broker.dead_letters_by_queue))

    def queues(self):
        out = []
        for name in self.queue_names():
            waiting = self.broker.queues.get(name)
            delayed = self.broker.queues.get(f"{name}.DQ")
            out.append({"queue": name, "waiting": waiting.qsize() if waiting else 0,
                        "delayed": delayed.qsize() if delayed else 0, "in_progress": None,
                        "dead": len(self.broker.dead_letters_by_queue.get(name, []))})
        return out

    def failed(self, queue=None, limit=50):
        items = []
        for name, proxies in self.broker.dead_letters_by_queue.items():
            if queue and _base(name) != queue:
                continue
            items += [describe(p._message, p.message_id, _base(name)) for p in proxies]
        items.sort(key=lambda i: i["failed_at"] or datetime.datetime.min, reverse=True)
        return items[:limit]

    def _take(self, failed_id):
        for name, proxies in self.broker.dead_letters_by_queue.items():
            for proxy in list(proxies):
                if proxy.message_id == failed_id:
                    proxies.remove(proxy)
                    return proxy._message, _base(name)
        return None, None

    def retry(self, failed_id):
        message, queue = self._take(failed_id)
        if message is None:
            return None
        self.broker.enqueue(_fresh(message))
        return {"actor": message.actor_name, "queue": queue}

    def discard(self, failed_id):
        message, queue = self._take(failed_id)
        return None if message is None else {"actor": message.actor_name, "queue": queue}


class RedisInspector:
    def __init__(self, broker):
        self.broker = broker
        self.client = broker.client
        self.ns = broker.namespace

    def _key(self, *parts):
        return ":".join((self.ns, "".join(parts)))

    def queue_names(self):
        names = {_base(q) for q in self.broker.get_declared_queues()}
        for key in self.client.scan_iter(match=f"{self.ns}:*.XQ", count=500):
            key = key.decode() if isinstance(key, bytes) else key
            names.add(key[len(self.ns) + 1:-3])
        return sorted(n for n in names if not n.startswith("__"))

    def queues(self):
        out = []
        for name in self.queue_names():
            in_progress = 0
            for key in self.client.scan_iter(match=f"{self.ns}:__acks__.*.{name}", count=500):
                in_progress += self.client.scard(key)
            out.append({"queue": name, "waiting": self.client.llen(self._key(name)),
                        "delayed": self.client.hlen(self._key(name, ".DQ.msgs")), "in_progress": in_progress,
                        "dead": self.client.zcard(self._key(name, ".XQ"))})
        return out

    def failed(self, queue=None, limit=50):
        items = []
        for name in ([queue] if queue else self.queue_names()):
            pairs = self.client.zrevrange(self._key(name, ".XQ"), 0, limit - 1, withscores=True)
            if not pairs:
                continue
            ids = [i.decode() if isinstance(i, bytes) else i for i, _ in pairs]
            raw = self.client.hmget(self._key(name, ".XQ.msgs"), ids)
            for (failed_id, (_, score)), data in zip(zip(ids, pairs), raw):
                if data is not None:
                    items.append(describe(Message.decode(data), failed_id, name, _ms_to_dt(score)))
        items.sort(key=lambda i: i["failed_at"] or datetime.datetime.min, reverse=True)
        return items[:limit]

    def _take(self, failed_id):
        for name in self.queue_names():
            data = self.client.hget(self._key(name, ".XQ.msgs"), failed_id)
            if data is None:
                continue
            pipe = self.client.pipeline()
            pipe.zrem(self._key(name, ".XQ"), failed_id)
            pipe.hdel(self._key(name, ".XQ.msgs"), failed_id)
            removed = pipe.execute()[1]
            if removed:                                     # another admin may have taken it meanwhile
                return Message.decode(data), name
        return None, None

    def retry(self, failed_id):
        message, queue = self._take(failed_id)
        if message is None:
            return None
        self.broker.enqueue(_fresh(message))
        return {"actor": message.actor_name, "queue": queue}

    def discard(self, failed_id):
        message, queue = self._take(failed_id)
        return None if message is None else {"actor": message.actor_name, "queue": queue}


def inspector(broker=None):
    if broker is None:
        from jobs.runtime import broker as current
        broker = current
    return StubInspector(broker) if isinstance(broker, StubBroker) else RedisInspector(broker)
