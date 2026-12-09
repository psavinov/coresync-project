"""Matching load test (I-06.25, plans/06 §6.8): synthetic users, then the nightly job, timed.

    backend/.venv/bin/python backend/scripts/matching_load_test.py --users 100000 --workers 8 [--profile] [--keep]
    backend/.venv/bin/python backend/scripts/matching_load_test.py --users 2000 --mock      # quick, in memory

It never touches real data: it writes to `<database_name>_loadtest` on the configured MONGO_URI (or `--database`,
which must end in `_loadtest`), refuses a non-empty one unless `--reset`, and drops it afterwards unless `--keep`.

Synthetic data aims at realistic shapes, not real people:
* 120 value keys with Zipf-like popularity (a few values like family/health are very common, most are rare), 3–10
  values per user with weights 1–5, so top-5 overlap and candidate counts look like a real catalogue;
* languages en 60 % / es 25 % / ru 15 % (+ a second language for 20 %), 12 countries, intents, life stages;
* 90 % discoverable and eligible; activity spread over the last 60 days; some goals with categories.

Output: total time of the nightly run (`recompute_active_matches` path), per-user p50/p95/max, candidates per user,
rows written; with `--profile` the top functions by cumulative time. Target: < 10 minutes for 100k on a laptop.
"""
import argparse
import cProfile
import datetime as dt
import io
import pstats
import random
import statistics
import time

from flask import Flask

from util.time_util import utcnow

VALUE_KEYS = [f"v{i:03d}" for i in range(120)]
CATEGORIES = ["health", "family", "career", "finance", "growth", "fun", "community", "spirit"]
COUNTRIES = ["ES", "RU", "US", "GB", "MX", "AR", "DE", "FR", "UA", "KZ", "CO", "PL"]
INTENTS = ["accountability_partner", "mentor", "mentee", "discussion", "local_meetups", "just_browsing"]
STAGES = ["student", "early_career", "established_career", "career_change", "parent_young_kids", "entrepreneur",
          "retired", "other", None]


def _weights(n, s=1.1):
    return [1 / (rank ** s) for rank in range(1, n + 1)]


def generate(db, users, seed=7, now=None, batch=5000):
    """Insert `users` synthetic users with profiles, values and goals. Returns the number inserted."""
    now = now or utcnow()
    rng = random.Random(seed)
    popularity = _weights(len(VALUE_KEYS))
    db.value_templates.insert_many([{"_id": k, "category": CATEGORIES[i % len(CATEGORIES)], "active": True,
                                     "i18n": {"en": {"title": k}}} for i, k in enumerate(VALUE_KEYS)])
    buf = {"users": [], "profiles": [], "values": [], "goals": []}

    def flush():
        for name, docs in buf.items():
            if docs:
                db[name].insert_many(docs, ordered=False)
                docs.clear()

    for n in range(users):
        uid = f"lt{n:07d}"
        keys = []
        while len(keys) < rng.randint(3, 10):
            key = rng.choices(VALUE_KEYS, popularity)[0]
            if key not in keys:
                keys.append(key)
        weights = {k: rng.randint(1, 5) for k in keys}
        top = sorted(keys, key=lambda k: (-weights[k], keys.index(k)))[:5]
        first = rng.choices(["en", "es", "ru"], [60, 25, 15])[0]
        languages = [first] + ([rng.choice([lang for lang in ("en", "es", "ru") if lang != first])]
                               if rng.random() < 0.2 else [])
        discoverable = rng.random() < 0.9
        buf["users"].append({"_id": uid, "email": f"{uid}@loadtest.invalid", "email_verified": True,
                             "date_of_birth": dt.datetime(rng.randint(1950, 2004), rng.randint(1, 12), 1),
                             "create_date": now - dt.timedelta(days=rng.randint(8, 900)),
                             "last_active_at": now - dt.timedelta(hours=rng.randint(0, 24 * 60)),
                             "timezone": rng.choice(["Europe/Madrid", "Europe/Moscow", "America/New_York", "UTC"])})
        buf["profiles"].append({"_id": uid, "handle_lc": uid, "languages": languages, "country": rng.choice(COUNTRIES),
                                "intents": rng.sample(INTENTS, rng.randint(1, 2)), "life_stage": rng.choice(STAGES),
                                "social": {"discoverable": discoverable, "invites_from": "matches",
                                           "consent_matching_values": {"granted": discoverable}},
                                "derived": {"top_values": top, "streak_days": rng.choice([0, 0, 1, 3, 7, 14, 30])}})
        for k in keys:
            buf["values"].append({"_id": f"{uid}-{k}", "user_id": uid, "title": k, "template_key": k,
                                  "weight": weights[k], "archived_at": None})
        for g in range(rng.randint(0, 3)):
            buf["goals"].append({"_id": f"{uid}-g{g}", "user_id": uid, "value_id": f"{uid}-{rng.choice(keys)}",
                                 "title": "goal", "weight": 1, "archived_at": None})
        if len(buf["users"]) >= batch:
            flush()
    flush()
    return users


def _chunk(db, ids, now):
    """Recompute `ids` with one BatchCache, as `jobs.matching.recompute_match_chunk` does. (timings, sizes)."""
    from social import matching
    cache = matching.BatchCache(now, members=lambda: matching.active_user_ids(db, now))
    timings, sizes = [], []
    for uid in ids:
        t0 = time.perf_counter()
        sizes.append(matching.recompute_for(db, uid, now, cache=cache))
        timings.append(time.perf_counter() - t0)
    return timings, sizes


def _chunk_in_process(job):
    """A worker process: its own client and app context (spawned, so nothing is shared)."""
    uri, name, secret, ids, now = job
    from pymongo import MongoClient
    client = MongoClient(uri, serverSelectionTimeoutMS=10000)
    try:
        with app_for(secret).app_context():
            return _chunk(client[name], ids, now)
    finally:
        client.close()


def run(db, now=None, limit=None, workers=1, uri=None, secret="load-test"):
    """The nightly path over every active discoverable user, in CHUNK-sized chunks like the job; with `workers` > 1
    the chunks run in that many processes (needs `uri`). Returns a stats dict; `seconds` is wall time."""
    from jobs.matching import CHUNK
    from social import matching
    now = now or utcnow()
    ids = matching.active_user_ids(db, now)[:limit]
    chunks = [ids[i:i + CHUNK] for i in range(0, len(ids), CHUNK)]
    timings, sizes = [], []
    started = time.perf_counter()
    if workers > 1:
        import multiprocessing
        with multiprocessing.get_context("spawn").Pool(workers) as pool:
            for t, z in pool.imap_unordered(_chunk_in_process, [(uri, db.name, secret, c, now) for c in chunks]):
                timings += t
                sizes += z
    else:
        for c in chunks:
            t, z = _chunk(db, c, now)
            timings += t
            sizes += z
    total = time.perf_counter() - started
    timings.sort()
    return {"users": len(ids), "workers": workers, "seconds": round(total, 2),
            "per_user_ms": {"p50": round(1000 * statistics.median(timings), 2) if timings else 0,
                            "p95": round(1000 * timings[int(0.95 * (len(timings) - 1))], 2) if timings else 0,
                            "max": round(1000 * timings[-1], 2) if timings else 0},
            "list_size_avg": round(statistics.mean(sizes), 1) if sizes else 0,
            "rows": db.match_candidates.count_documents({})}


def app_for(secret):
    app = Flask("matching_load_test")
    app.config.update(secret_key=secret)
    return app


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--users", type=int, default=100_000)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--database", help="must end in _loadtest (default: <database_name>_loadtest)")
    parser.add_argument("--mock", action="store_true", help="in-memory mongomock (slow; for checking the script)")
    parser.add_argument("--reset", action="store_true", help="empty the load-test database first")
    parser.add_argument("--keep", action="store_true", help="keep the data afterwards")
    parser.add_argument("--limit", type=int, help="time only the first N users")
    parser.add_argument("--profile", action="store_true", help="print the top functions by cumulative time")
    parser.add_argument("--workers", type=int, default=1, help="parallel processes, like nightly chunks on N workers")
    args = parser.parse_args(argv)

    from config import load_config
    from db.indexes import EXPECTED_INDEXES, create_indexes
    config = load_config()
    name = args.database or f"{config['database_name']}_loadtest"
    if not name.endswith("_loadtest"):
        parser.error("the database name must end in _loadtest")
    if args.mock and args.workers > 1:
        parser.error("--workers needs a real MongoDB")
    if args.mock:
        import mongomock
        client = mongomock.MongoClient()
    else:
        from pymongo import MongoClient
        client = MongoClient(config["mongo_uri"], serverSelectionTimeoutMS=10000)
    db = client[name]
    if db.list_collection_names() and not args.reset:
        parser.error(f"{name} is not empty: pass --reset to empty it")
    client.drop_database(name)
    create_indexes(db, [spec for spec in EXPECTED_INDEXES if "expireAfterSeconds" not in spec[2]])

    t0 = time.perf_counter()
    generate(db, args.users, args.seed)
    print(f"generated {args.users} users in {time.perf_counter() - t0:.1f}s into {name}")
    with app_for(config.get("secret_key") or "load-test").app_context():
        profiler = cProfile.Profile() if args.profile else None
        if profiler:
            profiler.enable()
        stats = run(db, limit=args.limit, workers=args.workers, uri=config["mongo_uri"],
                    secret=config.get("secret_key") or "load-test")
        if profiler:
            profiler.disable()
            out = io.StringIO()
            pstats.Stats(profiler, stream=out).sort_stats("cumulative").print_stats(25)
            print(out.getvalue())
    print(stats)
    verdict = "PASS" if stats["seconds"] < 600 else "FAIL"
    print(f"{verdict}: {stats['users']} users in {stats['seconds'] / 60:.1f} min (target < 10 min)")
    if not args.keep:
        client.drop_database(name)
    return 0 if verdict == "PASS" else 1
