# Database migrations

```bash
cd backend/src
../.venv/bin/python -m migrations status            # [x] applied, [ ] pending
../.venv/bin/python -m migrations upgrade           # apply all pending (takes a lock)
../.venv/bin/python -m migrations upgrade --to 0003_x
../.venv/bin/python -m migrations downgrade 0003_x  # dev only, needs down(db)
```

In Docker: `docker compose run --rm migrate` (runs automatically before `api` starts).

## Suggestion templates (seed)

Migration `0011_suggestion_templates` seeds `value_templates` (and goal/action templates once the content waves
land) from [`content/suggestions/`](../../../content/suggestions/README.md) as an EN draft import. After editing the YAML, publish with:

```bash
cd backend/src
../.venv/bin/python -m suggestions.importer --dry-run --draft   # what would change
../.venv/bin/python -m suggestions.importer --draft             # apply (drop --draft once RU/ES are complete)
```

The import never deletes: removed ids are deactivated. In Docker the `migrate` service mounts [`./content`](../../../content/README.md) and sets
`SUGGESTIONS_CONTENT_DIR`; set `SUGGESTIONS_SEED=0` to skip the seed. The old `default_values` collection and its
`GET /default_values` alias were dropped in I-03.19 (migration 0024); the suggestions API (I-03.06) serves the catalogue.

## Writing a migration

1. Add `versions/NNNN_short_description.py` (next free number, lowercase snake case).
2. Define `up(db)`; add `down(db)` if it can be reverted safely.
3. **Idempotent:** running `up` twice must not fail or duplicate data
   (use upserts, `$exists` filters, `create_index` with a fixed name).
4. **Batch large collections** with `migrations.runner.batched(collection, query)`.
5. Add a test in `backend/test/test_migrations.py` against a fixture DB
   (mongomock), including a second run that changes nothing.

## Expand → migrate → contract

Never rename or drop something the running code still uses. Split breaking changes over releases:

| Release | Step | Example: rename `notifications` → `reminder_skips` |
|---------|------|------------------------------------------------------|
| N | **Expand**: add the new field/collection; code writes both, reads new with fallback to old | create `reminder_skips`; write both; read new, fall back to old |
| N | **Migrate**: backfill in batches | copy old documents |
| N+1 | **Contract**: remove the old field/collection and the fallback | drop `notifications` (skips) |

## How it works

- Applied versions are recorded in `schema_migrations` (`_id` = version, `applied_at`, `duration_ms`).
- A lease document in `migration_locks` (10 min TTL) makes sure only one runner migrates;
  others wait (up to 5 min) and then find nothing pending.
- `/health/ready` reports `migrations: error` while any migration is pending.
