# B-123 · Old images pile up on the production host: deploy cleanup is a manual reminder

| Field | Value |
|-------|-------|
| **ID** | B-123 |
| **Type** | Bug (operations) |
| **Status** | ✅ Fixed |
| **Severity** | S2 Major |
| **Area** | Ops (`scripts/`, `docs/runbooks/deploy-rollback.md`, `docs/runbooks/production-host.md`, `docs/runbooks/job-backlog.md`) |
| **Found in** | Alert review (local Docker disk: 2.4 GB build cache, 2.4 GB unused images, 266 volumes) |
| **Related tasks** | B-099, B-122, SF-033 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Done.

## Description

Every deploy builds three new images (`coresync-api`, `coresync-worker` with the embeddings model, `coresync-web`) and leaves build cache behind. Removing old ones is one line under "After" in `deploy-rollback.md` ("keep the last three tags; `docker image prune` the rest"): nothing does it, nothing checks it, and plain `docker image prune` removes only dangling images, not old tags. The host disk fills release by release, the same way the local one did before B-099.

Smaller leak in the same area: the "pause one queue" procedure in `job-backlog.md` starts `worker-no-email` with `run -d` and removes it with `docker rm -f`, which leaves its anonymous volumes.

## Fix

- `scripts/prune_images.sh`: per `coresync-*` repository (registry prefix allowed) keeps the newest `KEEP` images (default 3; all tags of one image count as one release) and every image a container uses, running or stopped; removes the other tags, then `docker image prune -f` and `docker builder prune -f --filter until=168h` (`BUILD_CACHE_UNTIL`). Never touches containers or volumes; `DRY_RUN=1` lists only; a failed removal is reported and the run goes on; bad `KEEP` exits 2.
- `backend/test/test_prune_images.py` (fake `docker` on PATH): keep/remove per repo, aliased tags, in-use images, dry run, other repos and dangling tags untouched, failed removal, bad `KEEP`. 9 passed.
- Real Docker (throwaway `prunetest-app` images, `IMAGE_PREFIX=prunetest-`): v1 in a stopped container kept, newest two images (incl. `latest` = `v6`) kept, older tags removed; throwaway images and container removed afterwards. The run's dangling-image prune freed 1.87 GB of local dangling images.
- Docs: deploy step + "After" in `deploy-rollback.md`; daily housekeeping timers in `production-host.md`; `edge-host.md` disk step; `job-backlog.md` now `docker rm -fv worker-no-email`.

## Steps to reproduce

1. Deploy several tags as in `deploy-rollback.md`.
2. `docker image ls coresync-worker` → every tag is still there; `docker system df` grows with each release.

## Expected

The deploy keeps the running tag plus the last few (rollback targets) and removes older tags, dangling images and old build cache by itself, also when the step is forgotten.

## Actual

Manual, easily skipped, and the documented command doesn't remove old tags.

## Analysis

`scripts/prune_images.sh`: per CoreSync repository keep the newest `KEEP` tags (default 3) and any tag a container still uses; remove the rest; then `docker image prune -f` and `docker builder prune -f --filter until=168h`. Never touches volumes. `DRY_RUN=1` lists only. Run it as the last deploy step and daily from the host timer next to `prune_container_logs.sh`. Fix `job-backlog.md` to `docker rm -fv`.

## Acceptance criteria

- [x] `scripts/prune_images.sh` with `KEEP` and `DRY_RUN`; never removes an image a container uses or the newest `KEEP` tags; never touches volumes.
- [x] Deploy section of `deploy-rollback.md` runs it; `production-host.md` schedules it daily; `edge-host.md` disk step points to it.
- [x] `job-backlog.md` removes the paused worker with its volumes.
- [x] Tested locally with throwaway tags (dry run and real run).
