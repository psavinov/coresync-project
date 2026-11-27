"""SSE load test (plans/11 I-08.20): many concurrent streams on the events service, delivery latency, and API
latency while they are open. Runs inside the compose network from the API image (gevent, redis, pymongo and the
backend code are there); start it with scripts/load/run_sse_load.sh.

    python /load/sse_load.py --streams 10000 --burst-rounds 3 --steady-seconds 20 --steady-rate 50

1. Seeds throwaway users (`load-<run>-N`, 5 streams each, the per-user maximum) and signs access tokens.
2. Opens the streams, spread over every address the `events` name resolves to (scaled containers).
3. Publishes `load.ping` events through Redis (`user:<id>`, the channel notify() uses), stamped with the send time:
   a steady rate of random users, then bursts with one event per user (every stream gets a frame at once).
4. Measures, per received frame, send → receive latency (client side: includes Redis, router, queue, socket and
   this client's own parsing), lost frames, and p50/p95 of `GET /users/<id>/values` on the API before and during.
5. Writes scripts/load/results/sse-<timestamp>.json and deletes the seeded users.
"""
from gevent import monkey

monkey.patch_all()

import argparse  # noqa: E402
import datetime  # noqa: E402
import http.client  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import os  # noqa: E402
import random  # noqa: E402
import socket  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
import uuid  # noqa: E402

import gevent  # noqa: E402
import gevent.event  # noqa: E402
import redis  # noqa: E402
from pymongo import MongoClient  # noqa: E402

sys.path.insert(0, "/app/src")
STREAMS_PER_USER = 5


def pct(values, p):
    if not values:
        return None
    ordered = sorted(values)
    return round(ordered[min(len(ordered) - 1, max(0, math.ceil(p / 100 * len(ordered)) - 1))], 4)


def summary(values):
    return {"count": len(values), "p50": pct(values, 50), "p95": pct(values, 95), "p99": pct(values, 99),
            "max": round(max(values), 4) if values else None}


class Stats:
    def __init__(self):
        self.connected = 0
        self.failed = {}
        self.dropped = 0
        self.latencies = []
        self.received = {}            # seq -> frames received
        self.connect_times = []


def resolve(host, port):
    return sorted({info[4][0] for info in socket.getaddrinfo(host, port, proto=socket.IPPROTO_TCP)})


def open_stream(ip, port, token, stats, stop):
    started = time.monotonic()
    try:
        conn = http.client.HTTPConnection(ip, port, timeout=60)
        conn.request("GET", "/events/stream", headers={"Authorization": f"Bearer {token}", "Accept": "text/event-stream"})
        resp = conn.getresponse()
    except Exception as exc:
        stats.failed[type(exc).__name__] = stats.failed.get(type(exc).__name__, 0) + 1
        return
    if resp.status != 200:
        stats.failed[f"HTTP {resp.status}"] = stats.failed.get(f"HTTP {resp.status}", 0) + 1
        return
    connected = False
    event = data = None
    try:
        while not stop.is_set():
            line = resp.fp.readline()
            if not line:
                break
            line = line.decode().rstrip("\n")
            if line.startswith("event: "):
                event = line[7:]
            elif line.startswith("data: "):
                data = line[6:]
            elif line == "":
                if event == "unread.count" and not connected:
                    connected = True
                    stats.connected += 1
                    stats.connect_times.append(time.monotonic() - started)
                elif event == "load.ping":
                    payload = json.loads(data)
                    stats.latencies.append(time.time() - payload["sent"])
                    stats.received[payload["seq"]] = stats.received.get(payload["seq"], 0) + 1
                event = data = None
    except Exception:
        pass
    if connected and not stop.is_set():
        stats.dropped += 1
    try:
        conn.close()
    except Exception:
        pass


def api_probe(host, port, user_id, token, seconds, out):
    deadline = time.monotonic() + seconds
    conn = http.client.HTTPConnection(host, port, timeout=10)
    while time.monotonic() < deadline:
        started = time.monotonic()
        try:
            conn.request("GET", f"/users/{user_id}/values", headers={"Authorization": f"Bearer {token}",
                                                                     "X-CoreSync-Client": "web"})
            resp = conn.getresponse()
            resp.read()
            if resp.status == 200:
                out.append(time.monotonic() - started)
        except Exception:
            conn = http.client.HTTPConnection(host, port, timeout=10)
        gevent.sleep(0.05)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--streams", type=int, default=10000)
    ap.add_argument("--events", default="events:8001", help="host:port; every address the host resolves to is used")
    ap.add_argument("--api", default="api:8000")
    ap.add_argument("--ramp", type=int, default=1000, help="new streams per second")
    ap.add_argument("--steady-seconds", type=float, default=20)
    ap.add_argument("--steady-rate", type=float, default=50, help="events per second to random users")
    ap.add_argument("--burst-rounds", type=int, default=3, help="rounds of one event per user")
    ap.add_argument("--probe-seconds", type=float, default=10)
    ap.add_argument("--connect-timeout", type=float, default=120)
    ap.add_argument("--out", default="/load/results")
    args = ap.parse_args()

    from app_factory import create_app
    from auth.tokens import issue_token
    app = create_app({"access_token_minutes": 120}, service="events")
    db = MongoClient(os.environ["MONGO_URI"])[os.environ["DATABASE_NAME"]]
    bus = redis.Redis.from_url(os.environ["REDIS_URL"])
    run = uuid.uuid4().hex[:8]
    n_users = math.ceil(args.streams / STREAMS_PER_USER)
    now = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
    users = [{"_id": f"load-{run}-{i}", "name": "Load", "email": f"load-{run}-{i}@example.invalid", "source": "CORESYNC",
              "agreed_with_terms": True, "create_date": now, "last_modified_date": now} for i in range(n_users)]
    db.users.insert_many(users)
    with app.app_context():
        tokens = {u["_id"]: issue_token(u) for u in users}
    events_host, events_port = args.events.rsplit(":", 1)
    api_host, api_port = args.api.rsplit(":", 1)
    ips = resolve(events_host, int(events_port))
    print(f"run {run}: {args.streams} streams, {n_users} users, events at {ips}", flush=True)

    stats, stop, greenlets = Stats(), gevent.event.Event(), []
    report = {"run": run, "started": now.isoformat() + "Z", "args": vars(args), "events_addresses": ips}
    try:
        baseline = []
        api_probe(api_host, int(api_port), users[0]["_id"], tokens[users[0]["_id"]], args.probe_seconds, baseline)
        report["api_baseline_seconds"] = summary(baseline)
        print("API baseline", report["api_baseline_seconds"], flush=True)

        t0 = time.monotonic()
        for i in range(args.streams):
            user = users[i // STREAMS_PER_USER]
            greenlets.append(gevent.spawn(open_stream, ips[i % len(ips)], int(events_port), tokens[user["_id"]],
                                          stats, stop))
            if args.ramp and (i + 1) % args.ramp == 0:
                gevent.sleep(1)
        deadline = time.monotonic() + args.connect_timeout
        while stats.connected + sum(stats.failed.values()) < args.streams and time.monotonic() < deadline:
            gevent.sleep(0.5)
        report["connect"] = {"opened": stats.connected, "failed": stats.failed, "seconds": round(time.monotonic() - t0, 1),
                             "per_stream_seconds": summary(stats.connect_times)}
        print("connected", report["connect"], flush=True)

        loaded = []
        probe = gevent.spawn(api_probe, api_host, int(api_port), users[0]["_id"], tokens[users[0]["_id"]],
                             args.probe_seconds, loaded)
        expected, seq = {}, 0

        def publish(user_index):
            nonlocal seq
            seq += 1
            uid = users[user_index]["_id"]
            sent = time.time()
            bus.publish(f"user:{uid}", json.dumps({"event": "load.ping", "data": {"seq": seq, "sent": sent},
                                                   "published_at": sent}))
            first = user_index * STREAMS_PER_USER
            expected[seq] = max(0, min(STREAMS_PER_USER, stats.connected - first, args.streams - first))

        steady_end = time.monotonic() + args.steady_seconds
        while time.monotonic() < steady_end:
            publish(random.randrange(n_users))
            gevent.sleep(1 / args.steady_rate)
        steady_seqs = seq
        burst_times = []
        for _ in range(args.burst_rounds):
            started = time.monotonic()
            for index in range(n_users):
                publish(index)
            burst_times.append(round(time.monotonic() - started, 2))
            gevent.sleep(3)
        gevent.sleep(5)                                           # let the last frames arrive
        probe.join()
        report["api_loaded_seconds"] = summary(loaded)

        received = sum(stats.received.values())
        expected_total = sum(expected.values())
        report["delivery"] = {
            "events_published": seq, "steady_events": steady_seqs, "burst_rounds": args.burst_rounds,
            "burst_publish_seconds": burst_times, "frames_expected": expected_total, "frames_received": received,
            "frames_lost": max(0, expected_total - received), "streams_dropped": stats.dropped,
            "latency_seconds": summary(stats.latencies),
        }
        print("delivery", report["delivery"], flush=True)
        print("API during load", report["api_loaded_seconds"], flush=True)
    finally:
        stop.set()
        gevent.killall(greenlets, block=False)
        db.users.delete_many({"_id": {"$regex": f"^load-{run}-"}})
        report["finished"] = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None).isoformat() + "Z"
        os.makedirs(args.out, exist_ok=True)
        path = os.path.join(args.out, f"sse-{datetime.datetime.now():%Y%m%d-%H%M%S}.json")
        with open(path, "w") as fh:
            json.dump(report, fh, indent=2)
        print("results:", path, flush=True)


if __name__ == "__main__":
    main()
