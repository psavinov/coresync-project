# SR-15 · Files: uploads, avatars, exports, imports, reports

| Field | Value |
|-------|-------|
| **ID** | SR-15 |
| **Type** | Review |
| **Status** | ✅ Done |
| **Phase** | P3 · Feature deep dives |
| **Estimate** | 0.5 d |
| **Depends on** | SR-07 |
| **Standards** | ASVS V5 (file handling), GDPR Art. 15/20 |
| **Related tasks** | plan 05, plan 02 |
| **Owner** | Claude (review pass) |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Scope confirmed: code paths, routes and data listed
- [x] 2. Review checklist walked (every item ticked or marked N/A with a reason)
- [x] 3. Suspected issues verified (PoC, test or config evidence)
- [x] 4. Findings filed as `Findings/SF-NNN-*.md` and listed below
- [x] 5. Summary written, outputs saved, review marked ✅

### Resume notes

- **Update:** "open" below means at the time of this review. Now: fixed: SF-010, SF-011, SF-020, SF-021.
- Done. SF-020 (S3 upload size) and SF-021 (export misses avatar) open.

## Objective

Files in and out can't carry malware, metadata leaks, traversal, or other users' data.

## Scope

**In:**

- Avatar upload, attachments, data export (DSAR), report/PDF generation, any import, object storage (MinIO/S3) bucket policies

**Out:** see README rules of engagement.

## Review checklist

- [x] Upload → avatars: declared type/size checked at `upload-url`, then on `confirm` the object size is re-checked, Pillow must detect the declared format, ≤ 40 MP, `verify()`, first frame only, EXIF-transposed, centre-cropped, re-encoded to 256 px WebP from raw pixels (no EXIF/GPS/XMP/ICC), random key under `u/<id>/avatar/`; upload and previous avatar deleted (`storage/avatars.py`). Support screenshots: data-URL, magic bytes, ≤ 2 MB, staff-only, served as attachment with `nosniff` (not re-encoded: metadata kept, acceptable for a user-sent support file, noted for SR-21). Import: text only (CSV/JSON), ≤ 1 MB, ≤ 500 rows. **S3 presigned PUT doesn't bind the size → SF-020**
- [x] Storage → bucket created with the default private ACL, no bucket policy; objects reached only via signed, expiring tokens (avatar URL 1–2 h bucketed; storage tokens 5 min, one key + one operation); responses carry `nosniff`, `Content-Security-Policy: default-src 'none'; sandbox`, private cache; keys validated by `check_key` (no `..`, `//`); no listing route
- [x] Decompression / pixel floods → `Image.MAX_IMAGE_PIXELS = 40 MP` plus explicit width × height check before decoding; decoder errors → 415; 2 MB cap on avatars and screenshots, 10 MB on GridFS PUT, 12 MiB app body cap (SF-010). No PDF or archive input anywhere
- [x] Export → `GET /users/<id>/export` (owner only via `token_required`), 3/h, synchronous ZIP with `Content-Disposition: attachment` and `no-store`; collections driven by the erasure registry so erase ⇔ export stay in step; secrets stripped (password/refresh hashes, MFA secret, token-hash ids, webhook secrets); analytics events and social data included; 200k-document cap → 413 with a support route. Not async/expiring-link (acceptable at current size). **Avatar picture missing → SF-021**. No re-auth needed (access token is in memory, 15 min; accepted, see SR-05)
- [x] Report/PDF rendering → N/A: reports are JSON + client-side charts; no server-side HTML/PDF renderer and no server fetch of user URLs (only webhooks, SR-07/SF-011)
- [x] Deleted files → replaced/removed avatars deleted at once; account erasure deletes the user prefix (`_erase_objects`, logged and re-runnable if storage is down); screenshots live inside `support_tickets` and go with them. No CDN; avatar URLs may stay in a browser's private cache ≤ 1 h. S3 versioning/lifecycle is deployment config (noted in SF-020)

## Method & tools

crafted files (polyglots, EXIF samples, zip bombs), MinIO policy check

## Outputs

- Findings filed: SF-020, SF-021

## Findings

| ID | Finding | Severity | Status |
|----|---------|----------|--------|
| [SF-020](Findings/SF-020-s3-avatar-presigned-put-unbounded-size.md) | S3 presigned avatar upload doesn't bind the size (≤ 5 GB per account) | Low | ⬜ Open |
| [SF-021](Findings/SF-021-data-export-omits-avatar-image.md) | Data export omits the profile picture | Low | ⬜ Open |

## Summary

**Covered:** avatar pipeline (both storage backends), GridFS signed URL routes, support screenshots, data import
parser limits, data export contents, erasure of objects.

**Solid:** avatar re-encode from raw pixels (no metadata can survive), pixel-count guard, signed short-lived URLs with
sandbox CSP and `nosniff`, export generated from the erasure registry.

**Open:** SF-020 (S3 only; default GridFS is bounded), SF-021 (small completeness gap).

**Not done:** crafted-file run (polyglots, EXIF samples) against the live stack and an S3/RustFS PUT test: left for
SR-24.

## Acceptance criteria

- [x] Every checklist item is ticked or N/A with a reason
- [x] Every confirmed issue has an SF file; no finding lives only in notes
- [x] Outputs saved and linked above
