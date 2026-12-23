# I-05.12 · Avatar upload pipeline

| Field | Value |
|-------|-------|
| **ID** | I-05.12 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 1.5 d |
| **Depends on** | I-05.11, I-05.04 |
| **Source** | [`05-user-profile.md`](../../05-user-profile.md) §5.5, 13 §13.3 Uploads |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. `POST /users/{id}/avatar/upload-url` (≤ 2 MB, JPEG/PNG/WebP) → presigned PUT
- [x] 2. `POST …/avatar/confirm` → re-encode to 256 px (Pillow), strip metadata, random key
- [x] 3. Signed GET URLs; FE upload with preview
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done: `backend/src/storage/avatars.py` (upload-url → presigned PUT; confirm → Pillow decode with 40 MP cap, real-format check, EXIF orientation, centre crop, 256 px WebP from raw pixels, random key `u/<id>/avatar/<hex>.webp`, upload + old avatar deleted; DELETE resets). Re-encode runs inline on confirm (milliseconds), not as a job. Responses carry `avatar_url` (signed `/api/v1/avatars/<token>`, expiry rounded to the hour so URLs repeat; S3 → 302 to a presigned GET), never the key. FE: Settings › Profile `AvatarSetting` with preview; ProfileBar, Contacts and Chat show it. CSP allows the API (and `REACT_APP_STORAGE_SERVER` for S3); local S3 buckets get a CORS rule. Tests: test_avatars.py, avatarSetting.test.js. Also: `make lock` now uses its own pip-tools venv, and the worker lock gained boto3/webauthn it had been missing.

## Value

Users can add a photo safely: size/type checked, re-encoded, EXIF/GPS stripped, served privately.

## Acceptance criteria

- [x] Uploaded GPS EXIF is gone after processing
- [x] Oversized/wrong-type files rejected

