# SF-021 · Data export omits the profile picture: only the storage key is exported

| Field | Value |
|-------|-------|
| **ID** | SF-021 |
| **Type** | Privacy finding |
| **Status** | ✅ Fixed |
| **Severity** | Low |
| **Fix now** | Yes: add avatar bytes to the export ZIP |
| **Area** | Backend · data export / Privacy · data subject rights |
| **Found in** | SR-15 (manual, code evidence) |
| **Reference** | GDPR Art. 15(3), 20 |
| **Related tasks** | SR-15, SR-21, I-05.10, I-05.12 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Fixed · ⚪ Accepted (risk accepted / false positive, with rationale below). Tick each step when it's finished and merged locally; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Confirmed (PoC / failing test / config evidence)
- [x] 2. Fix (or decision recorded for ⚪)
- [x] 3. Regression test
- [x] 4. Retested, docs/plans updated (ASVS sheet, RoPA, threat model as relevant), finding closed

### Resume notes

- **Fixed** — commit 37d6be9: `util/data_export.build_zip` adds `avatar.webp` (bytes from the storage backend) when `profiles.avatar_key` is set; a missing object or unreachable storage skips the file and logs. README and retention.md updated; tests for present/absent/missing object.
- Decision (owner, REPORT.md §3): Fix.
- Small change in `util/data_export.build_zip`; needs an owner yes (ZIP size grows by ≤ ~30 KB).

## Description

`util/data_export.collect` exports Mongo documents only. The avatar is stored in object storage
(`u/<id>/avatar/<random>.webp`); the export contains `profiles.avatar_key` but not the picture. Support-ticket
screenshots are inside `support_tickets` documents and are exported (as base64 via `bson.json_util`).

## Impact

The Art. 15 copy / Art. 20 portability set is incomplete for users with an uploaded picture (personal data, a photo
of the person). Re-encoded 256 px WebP, so the gap is small. Low.

## Steps to reproduce / evidence

`backend/src/util/data_export.py` (`collect`, `build_zip`): no `get_storage()` call; the README lists no image.

## Expected

`avatar.webp` in the ZIP when `profiles.avatar_key` is set; README mentions it.

## Analysis

In `build_zip`, fetch `get_storage().get(avatar_key)` (ignore a missing object) and `writestr("avatar.webp", …)`;
add a line to `README`. Keep the export complete by registry: consider a hook list of "object exports" next to
`_erase_objects`.

## Acceptance criteria

- [x] Export of a user with an avatar contains `avatar.webp` with the stored bytes (test)
