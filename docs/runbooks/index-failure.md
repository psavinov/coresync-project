# Mongo index failure

All indexes are declared in `backend/src/db/indexes.py` and created by migrations. The API checks them at start-up
and only **logs** a warning (`Missing index on <collection> …: run python -m migrations upgrade`), so a missing
index shows up as slow queries rather than errors — except unique indexes, whose absence lets duplicates in.
Tested on the E2E stack. Shorthand (`C`, `mongo`): [README](README.md).

## Symptoms

- "Missing index" warnings in `$C logs api`.
- p95 latency jumps on list endpoints (Grafana "p95 by route"), Mongo CPU high.
- `$C run --rm migrate` fails with `E11000 duplicate key` or "index build failed".

## 1. What's missing

```sh
$C run --rm api python -m db.check_indexes            # exit 1 + one "missing: …" line per index
$C run --rm migrate python -m migrations status       # any [ ] pending migrations?
```

- Pending migrations → `$C run --rm migrate` (that's the normal fix after a fresh restore or a skipped deploy step).
- Nothing pending but indexes missing (dropped by hand, restored from a dump without indexes) → step 2.

## 2. Recreate

```sh
$C run --rm api python -m db.check_indexes --fix      # "created; still missing: 0"
```

Index builds on large collections run in the background on MongoDB 4.2+, but still cost I/O: prefer a quiet hour
in production. Tested: dropped `action_logs.uniq_action_occurrence`, `check_indexes` reported it, `--fix` recreated it.

## 3. A unique index won't build (duplicates)

`--fix` or the migration fails with `E11000 duplicate key error … dup key: { … }`. Find the duplicates with the
index's keys (from the error or `db/indexes.py`), e.g. for `action_logs (action_id, occurrence_date)`:

```sh
mongo 'printjson(db.action_logs.aggregate([
  {$group: {_id: {a: "$action_id", d: "$occurrence_date"}, ids: {$push: "$_id"}, n: {$sum: 1}}},
  {$match: {n: {$gt: 1}}}, {$limit: 20}]).toArray())'
```

Decide which document wins (usually the newest `updated_at`), **back up first** ([backup-restore.md](backup-restore.md)),
delete the others by `_id`, then rerun `--fix`. Then find out how duplicates got in: a code path writing without
an upsert while the index was missing.

## 4. Slow queries without a missing index

The query may need an index nobody declared. Profile it: `mongo 'db.setProfilingLevel(1, {slowms: 100})'`, reproduce,
then `mongo 'db.system.profile.find().sort({ts: -1}).limit(5).pretty()'`. Add the index to `db/indexes.py` with a new
migration (`backend/src/migrations/README.md`), and set profiling back to 0.
