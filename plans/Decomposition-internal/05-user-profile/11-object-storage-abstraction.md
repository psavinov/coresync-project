# I-05.11 · Object storage abstraction (MinIO locally, GridFS fallback)

| Field | Value |
|-------|-------|
| **ID** | I-05.11 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 0.75 d |
| **Depends on** | I-12.03 |
| **Source** | [`05-user-profile.md`](../../05-user-profile.md) §5.3 avatar, 00 §5.1 |
| **Owner** | — |
| **Last updated** | (done: live RustFS test passed) |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `storage/` adapter: S3 API (boto3) with presigned PUT/GET; GridFS backend
- [x] 2. MinIO service in docker-compose with a private bucket
- [x] 3. Tests against MinIO (RustFS, owner-approved replacement)
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- **Done.** Owner chose **RustFS** as the local S3 (replaces MinIO, whose images can't be pulled). `docker compose --profile storage up -d s3` + `STORAGE_TEST_ENDPOINT=http://localhost:9000 pytest test/test_storage.py -k live` → **passed**: full contract, browser-style presigned PUT/GET round trip, and (added) the per-user prefix delete. GridFS stays the default.

- **Code done, live S3 test pending:** `backend/src/storage/` (`get_storage()`: put/get/head/delete/delete_prefix/presigned_put/presigned_get, `check_key`, `user_prefix` = `u/<id>/`). Backends: `s3.py` (boto3==1.44.18, path-style SigV4, STORAGE_PUBLIC_ENDPOINT for browser-facing presigned URLs, optional bucket creation) and `gridfs_backend.py` (GridFS layout written directly so mongomock works; presigned URLs = API `PUT/GET /api/v1/storage/<token>`, HMAC token with key, op, content type, deadline; previous SECRET_KEY accepted). STORAGE_BACKEND validated at startup (gridfs default; s3 needs STORAGE_BUCKET). Account erasure deletes the user's prefix. Migration **0040_object_storage** (GridFS indexes); `storage.*` classified in the deletion test. **MinIO → RustFS:** MinIO's Docker images can't be pulled any more (Docker Hub and quay.io refuse), so compose has `s3` = `rustfs/rustfs:1.0.7` (Apache-2.0, S3 API) in profile `storage`. Tests: `test/test_storage.py` runs one contract on both backends (S3 through moto==5.2.6, dev only) + signed-URL round trip + erasure; `test_live_s3` runs only with STORAGE_TEST_ENDPOINT. **Not run against a live S3**: starting the RustFS container was refused by this session's permission checks. Next step (owner): `docker compose --profile storage up -d s3`, then `STORAGE_TEST_ENDPOINT=http://localhost:9000 .venv/bin/python -m pytest -q test/test_storage.py -k live`; tick step 3 and mark ✅.

## Value

Avatars and exports get an S3-compatible home that works identically on a laptop and in production.

## Acceptance criteria

- [x] Switching backend is configuration only

