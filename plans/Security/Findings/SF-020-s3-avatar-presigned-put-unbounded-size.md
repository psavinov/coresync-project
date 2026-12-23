# SF-020 · S3 presigned avatar upload URL doesn't bind the size: up to 5 GB per account can be stored

| Field | Value |
|-------|-------|
| **ID** | SF-020 |
| **Type** | Security finding |
| **Status** | ✅ Fixed |
| **Severity** | Low |
| **Fix now** | Yes: presigned POST with content-length-range, testable against local RustFS |
| **Area** | Backend · storage (S3 backend) |
| **Found in** | SR-15 (manual, code evidence) |
| **Reference** | ASVS V5.2.1 (file size limits), CWE-400, CWE-770 |
| **Related tasks** | SR-15, I-05.11, I-05.12 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Fixed · ⚪ Accepted (risk accepted / false positive, with rationale below). Tick each step when it's finished and merged locally; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Confirmed (PoC / failing test / config evidence)
- [x] 2. Fix (or decision recorded for ⚪)
- [x] 3. Regression test
- [x] 4. Retested, docs/plans updated (ASVS sheet, RoPA, threat model as relevant), finding closed

### Resume notes

- **Fixed** — commit 7993179: S3 `presigned_put(..., size=)` signs `ContentLength` with the size declared and already validated at `upload-url`, so S3 rejects any other body length (unit test on `X-Amz-SignedHeaders`); GridFS already caps at 10 MB. Lifecycle rule for `u/*/avatar-upload/` (1 day) documented in `docs/deployment-options.md`. Not run against a live RustFS (profile not up): confirm with a 50 MB PUT in SR-24 / at rollout.
- Decision (owner, REPORT.md §3): Fix when S3 is used.
- Fix needs a check against RustFS/S3 (signed Content-Length or presigned POST with content-length-range) and the SPA upload code.

## Description

`POST /users/<id>/avatar/upload-url` checks the *declared* size (≤ 2 MB), then `S3Storage.presigned_put` signs only
bucket, key and `Content-Type` (`storage/s3.py:97-101`). S3 accepts a single PUT of up to 5 GB on that URL for 5
minutes. `confirm` deletes an oversized object, and the next `upload-url` deletes the pending prefix, but an upload
that is never confirmed stays until the account is deleted. The GridFS backend enforces 10 MB in
`storage/controller.put_object`, so only S3 deployments are affected.

## Impact

Storage cost/abuse: each account can park one object of up to 5 GB (20 URLs/h); with sign-up farming the bill grows.
No confidentiality impact (private bucket, keys under the user's prefix). Optional backend (default is GridFS) → Low.

## Steps to reproduce / evidence

Code reading as above: the presign call has no `ContentLength` parameter and no POST policy, and S3 SigV4 presigned PUTs accept any body length unless it is signed. Not run against RustFS (the `storage` compose profile wasn't up); SR-24 can confirm with a 50 MB PUT.

## Expected

The upload URL only accepts bodies up to `MAX_BYTES` (or the exact declared size).

## Analysis

Either sign `ContentLength=size` in `generate_presigned_url` (S3 then rejects any other length; the SPA already sends
the file it declared) or switch to `generate_presigned_post` with `["content-length-range", 1, MAX_BYTES]`. Also add a
bucket lifecycle rule expiring `u/*/avatar-upload/` after 1 day (deployment docs).

## Acceptance criteria

- [x] Presigned upload signs the length / range (unit test on the generated URL or policy); lifecycle rule documented
