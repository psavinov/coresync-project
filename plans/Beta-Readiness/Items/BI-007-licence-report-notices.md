# BI-007 · No licence report, no third-party notices

| Field | Value |
|-------|-------|
| **ID** | BI-007 |
| **Type** | Readiness item |
| **Status** | ✅ Done |
| **Priority** | Must |
| **Area** | Ops · legal / Frontend · footer |
| **Found in** | BR-09 |
| **Related tasks** | BR-09, BR-16 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Deferred (after beta start, with reason). Tick each step when it's finished and merged locally; then run `python3 plans/Beta-Readiness/sync-beta.py`.

- [x] 1. Gap confirmed (evidence: what's missing or failing)
- [x] 2. Done (code, config, document or decision)
- [x] 3. Verified on the beta/staging environment (test, drill or check)
- [x] 4. Docs/plans updated, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done.

## Gap

Nothing listed the licences of what we ship, and no notices were published (MIT/BSD/Apache require the copyright notice to travel with the software).

## Proposal

Done: `scripts/licence_report.py` (`make licences`, `make licences-check`, part of `make check`): production npm packages and the API/embeddings images' Python packages; fails on strong copyleft (GPL/AGPL/SSPL…), unknown licences or stale notices. Writes `public/third-party-notices.txt`, linked from the footer ("Open-source licences", en/es/ru). 0.25 d.

## Decision (only for ⚪ Deferred)

—

## Acceptance criteria

- [x] 55 npm + 84 Python packages: 0 strong copyleft, 0 unknown
- [x] Notices published and linked
- [x] Guard in `make check`
