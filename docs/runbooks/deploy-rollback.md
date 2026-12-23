# Deploy and roll back

Images are `coresync-api:<tag>` (API, events, scheduler, migrations), `coresync-worker:<tag>` (jobs; the API image plus
the local embeddings model, I-03.18) and `coresync-web:<tag>` (SPA), with the
tag from `IMAGE_TAG` (default `latest`). Deploy = build and start a new tag; roll back = start the previous tag.
Tested on the E2E stack. Shorthand (`C`, `APP`, `mongo`): [README](README.md); on a production host
`C` includes `docker-compose.prod.yml` and the profiles ([production-host.md](production-host.md)), and the SPA image
is built for the production API host by the override's `web.build.args`.

## Before you start

1. `make check` is green on the commit, and `make image-scan` passes (no fixable CRITICAL CVEs).
2. Note the tag that runs now: `$C ps --format '{{.Service}} {{.Image}}'` → this is your rollback target.
3. Check the release's migrations: `git diff <previous>..<new> --stat -- backend/src/migrations/versions/`.
   - Only additive ones (expand phase): rollback is just the previous image.
   - Anything that drops or rewrites data (contract phase): take a backup first
     ([backup-restore.md](backup-restore.md)) and plan the rollback as a restore.

## Deploy

```sh
export IMAGE_TAG=$(git rev-parse --short HEAD)
$C --profile web build api worker web                # coresync-api, coresync-worker, coresync-web :$IMAGE_TAG
$C run --rm migrate                                  # "Applied N migration(s)"; takes a lock, safe to re-run
$C up -d --wait --no-build $APP                      # waits for the health checks
$C --profile web up -d --wait --no-build web
scripts/prune_images.sh                              # B-123: keeps this tag + 2 rollback targets per image, drops older ones
```

Verify:

```sh
$C ps --format '{{.Service}} {{.Image}} {{.Status}}'   # every app service on the new tag, healthy
curl -s localhost:8000/health/ready                    # {"status": "ok", ... "migrations": "ok"}
                                                       # production host (no published API port): https://$API_HOST/health/ready
$C run --rm migrate python -m migrations status        # nothing pending ([ ])
$C run --rm api python -m db.check_indexes             # "all expected indexes exist"
```

Then watch the Grafana dashboard for 15 minutes: 5xx rate, p95 latency, job errors. Sign in on the SPA and open
Today once.

## Roll back

When the release misbehaves and a fix isn't minutes away:

```sh
IMAGE_TAG=<previous tag> $C up -d --wait --no-build $APP
IMAGE_TAG=<previous tag> $C --profile web up -d --wait --no-build web
```

Verify as above (the `migrate` status may list newer migrations as applied: that's expected after an additive
release, and the old code ignores the extra fields/indexes).

Revert a migration only when it breaks the old code and has a `down()`:
`IMAGE_TAG=<new tag> $C run --rm migrate python -m migrations downgrade <version>` (run it with the **new** image, which
has the migration file, before switching back). Without a `down()`, restore the backup taken before the deploy.

## Migration rehearsal (BI-012)

There is no production yet, so the rehearsal ran on the local E2E stack (`coresync-e2e`, Mongo 7 in Docker) with a
beta-sized dataset: 150 users created through the API by the k6 seed (values, goals, actions, 14 days of check-ins),
65 collections, 67,930 documents (25,200 check-ins). Script: revert and re-apply, snapshot counts and indexes of every
collection before and after, then `util/consistency.run_checks`.

| Step | Time | Result |
|------|-----:|--------|
| Fresh install: 60 migrations on an empty database (`migrate` service) | 17 s with container start | all applied |
| Upgrade with nothing pending | < 0.1 s | no-op |
| Revert the last 10 migrations, upgrade again | 0.02 s + 0.07 s | counts and indexes identical |
| Revert all 60, upgrade again (twice) | 0.1 s + 4.6 s | counts and indexes identical; consistency check: 0 findings |
| `scripts/backup.sh` | 1 s | 2.9 MB encrypted archive |
| `scripts/restore.sh` into an empty database | 5 s | 65 collections, documents, indexes and views identical |

Found and fixed (B-105): reverting failed at `0020` because its spec list also covers an index `0022` owns, and the
half-done `down()` left `reports` without an index after the next upgrade. Every `down()` now drops indexes with
`db.indexes.drop_index` (ignores one that's already gone); a test reverts and re-applies all migrations.

**Limit:** `0015` can't be reverted while the inbox (`notifications`, since `0021`) holds messages; it refuses without
changing anything. A code revert can't go further back than that; for anything older, restore the backup taken
before the deploy. In practice a rollback only reverts the newest migrations (see "Roll back").

## After

- Write down what happened (tag, time, symptom, rollback yes/no) in the release notes.
- Old images: the last deploy step (`scripts/prune_images.sh`, also run daily by the host timer) keeps the three
  newest images per repository and anything a container uses, and removes older tags, dangling images and build
  cache older than 7 days. To roll back further than two releases, pull or rebuild that tag first; `KEEP=5` keeps more.
