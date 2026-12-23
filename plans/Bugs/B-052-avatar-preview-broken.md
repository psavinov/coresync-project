# B-052 · Settings: the new profile picture's preview shows as a broken image

| Field | Value |
|-------|-------|
| **ID** | B-052 |
| **Type** | Bug |
| **Status** | ✅ Fixed |
| **Severity** | S3 Minor |
| **Area** | Frontend · settings / profile picture (`components/profile/AvatarSetting.js`), CSP `img-src` |
| **Found in** | Settings › Profile › Profile picture › Upload a picture |
| **Related tasks** | I-05.12, I-13.02 |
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

After picking a picture, the preview next to "Save picture" is a broken image. Saving works, and the saved picture
(served by the API) shows fine.

## Steps to reproduce

1. Settings › Profile › Upload a picture; pick a JPEG/PNG/WebP.
2. The preview is broken; Save picture → the real picture appears.

## Expected

The chosen picture shows as a preview before saving.

## Root cause

The preview used `URL.createObjectURL(file)` (a `blob:` URL). The enforced CSP (`security/headers.js`) has
`img-src 'self' data: <API>`, with no `blob:`, so the browser refused to load it ("Loading the image 'blob:…'
violates … img-src"). The saved picture comes from the API origin, which is allowed.

## Fix

- `AvatarSetting.js`: the preview is read with `FileReader.readAsDataURL` (`data:` is already allowed; the file is
  at most 2 MB), so the CSP doesn't need widening. A stale read is ignored/aborted when the file changes.

## Tests

- `avatarSetting.test.js`: the preview's `src` is a `data:image/…;base64,` URL and no object URL is made (fails
  without the fix).
- Frontend suite green (1309 tests). Checked in a real browser on the E2E stack with the enforced CSP: before, a CSP
  violation and `naturalWidth` 0; after, no violation and the picture renders (192 px).
