# DI-003 · Hero originals must be downloaded by hand

| Field | Value |
|-------|-------|
| **ID** | DI-003 |
| **Type** | Design item |
| **Status** | ✅ Done |
| **Priority** | Should |
| **Area** | Imagery |
| **Found in** | DS-16 |
| **Related tasks** | DS-16, BR-09 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Deferred (with reason). Tick each step when it's finished and merged locally; then run `python3 plans/Design/sync-design.py`.

- [x] 1. Gap confirmed (evidence: screenshot, measurement or user report)
- [x] 2. Done (code, asset, document or decision)
- [x] 3. Verified in the app (light + dark, mobile + desktop)
- [x] 4. Docs/plans updated, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Resolved by changing the source. The theme sets come from Wikimedia Commons, whose API exposes each file's licence and serves the originals, so no manual download is needed. The StockSnap/rawpixel shortlist is superseded (`hero-candidates/_superseded-unverified/`).

## Gap

The review previews in `hero-candidates/` are ~1 000 px wide (Openverse proxy). The full-size originals (3 000–8 000 px) can't be fetched automatically: StockSnap's CDN refuses direct downloads, rawpixel originals need a free account.

## Proposal

After the owner picks the image (DS-02), download the original by hand from the source page in `Hero-Image.md` (StockSnap "Download" button; rawpixel with a free account, or the identical CC0 file on Wikimedia Commons) into `frontend/coresync/assets-src/hero/`; DS-16 continues from there.

## Decision (only for ⚪ Deferred)

—

## Acceptance criteria

- [x] Original file of the chosen image is available locally with its source URL recorded
