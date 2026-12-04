"""Explain the reads behind GET endpoints against a real MongoDB and list collection scans (I-12.19).

    cd backend
    CAPTURE_QUERIES=/tmp/q.jsonl .venv/bin/python -m pytest -q          # record the reads (test/conftest.py)
    .venv/bin/python scripts/explain_queries.py /tmp/q.jsonl \\
        --uri "mongodb://root:<pw>@localhost:27017/?authSource=admin"   # a user that may create <db>_explain

Builds an empty scratch database `coresync_explain` with every migration applied (so exactly the production
indexes), explains one sample of each distinct query shape (collection + filter fields/operators + sort) with the
query planner, prints the shapes whose winning plan contains a COLLSCAN, and drops the scratch database (`--keep`
keeps it). Exit code 1 when a collection scan is found on a collection not in --allow.
"""
import argparse
import json
import os
import sys
from collections import defaultdict

from bson import json_util

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))

# Collections whose size is bounded by configuration or by the catalogue, not by users: reading them whole (the
# suggestion catalogue is loaded once and cached) or scanning a few documents is the right plan.
SMALL = {"roles", "rbac_settings", "flags", "flag_settings", "experiments", "schema_migrations", "migration_lock",
         "value_templates", "goal_templates", "action_templates", "analytics_salts"}


def shape(value):
    """The structure of a filter (field names and operators), with values replaced by their type."""
    if isinstance(value, dict):
        return {k: shape(v) if k.startswith("$") or isinstance(v, dict) else type(v).__name__ for k, v in sorted(value.items())}
    if isinstance(value, list):
        return [shape(v) for v in value[:1]]
    return type(value).__name__


def stages(plan):
    found = [plan.get("stage")]
    for key in ("inputStage", "queryPlan"):
        if isinstance(plan.get(key), dict):
            found += stages(plan[key])
    for child in plan.get("inputStages") or []:
        found += stages(child)
    return [s for s in found if s]


def winning(explained):
    planner = explained.get("queryPlanner")
    if planner is None:                                      # aggregate: first $cursor stage
        for stage in explained.get("stages") or []:
            if "$cursor" in stage:
                planner = stage["$cursor"]["queryPlanner"]
                break
        else:
            planner = (explained.get("shards") or {}) or {}
    return planner.get("winningPlan", {}) if planner else {}


def explain(db, entry):
    coll, op, flt = entry["collection"], entry["op"], entry["filter"] or {}
    if op in ("find", "find_one"):
        cmd = {"find": coll, "filter": flt}
        if entry.get("sort"):
            cmd["sort"] = dict((k, d) for k, d in entry["sort"])
        if op == "find_one":
            cmd["limit"] = 1
    elif op == "count":
        cmd = {"count": coll, "query": flt}
    elif op == "distinct":
        cmd = {"distinct": coll, "key": "_id", "query": flt}
    else:
        cmd = {"aggregate": coll, "pipeline": entry["pipeline"], "cursor": {}}
    return db.command("explain", cmd, verbosity="queryPlanner")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("capture")
    parser.add_argument("--uri", default=os.environ.get("MONGO_URI", "mongodb://localhost:27017"))
    parser.add_argument("--db", default="coresync_explain")
    parser.add_argument("--keep", action="store_true")
    parser.add_argument("--allow", default=",".join(sorted(SMALL)), help="comma-separated collections allowed to scan")
    args = parser.parse_args(argv)

    from pymongo import MongoClient
    from migrations import MigrationRunner
    os.environ.setdefault("SUGGESTIONS_SEED", "0")
    client = MongoClient(args.uri, serverSelectionTimeoutMS=5000)
    db = client[args.db]
    client.drop_database(args.db)
    MigrationRunner(db).upgrade()

    samples, endpoints = {}, defaultdict(set)
    with open(args.capture, encoding="utf-8") as fh:
        for line in fh:
            entry = json.loads(line, object_hook=json_util.object_hook)
            key = json.dumps([entry["collection"], entry["op"], shape(entry["filter"]), entry.get("sort"),
                              shape(entry.get("pipeline") or [])], sort_keys=True, default=str)
            samples.setdefault(key, entry)
            endpoints[key].add(entry["endpoint"])
    allow = {c for c in args.allow.split(",") if c}
    scans, errors = [], []
    for key, entry in samples.items():
        try:
            plan = stages(winning(explain(db, entry)))
        except Exception as exc:                             # e.g. $search, unsupported stages
            errors.append((entry, str(exc)[:120]))
            continue
        if "COLLSCAN" in plan:
            scans.append((entry, plan, sorted(endpoints[key])))
    if not args.keep:
        client.drop_database(args.db)

    blocking = [s for s in scans if s[0]["collection"] not in allow]
    print(f"{len(samples)} query shapes, {len(scans)} collection scans ({len(blocking)} on user-sized collections)")
    for entry, plan, eps in sorted(scans, key=lambda s: (s[0]["collection"] in allow, s[0]["collection"])):
        mark = "ok (small)" if entry["collection"] in allow else "SCAN"
        print(f"\n[{mark}] {entry['collection']} {entry['op']} filter={json.dumps(shape(entry['filter']))} "
              f"sort={entry.get('sort')} plan={'>'.join(plan)}")
        if entry.get("pipeline"):
            print(f"  pipeline={json.dumps(entry['pipeline'], default=str)[:200]}")
        print("  endpoints: " + ", ".join(eps[:6]))
    for entry, err in errors:
        print(f"\n[explain failed] {entry['collection']} {entry['op']}: {err}")
    return 1 if blocking else 0


if __name__ == "__main__":
    sys.exit(main())
