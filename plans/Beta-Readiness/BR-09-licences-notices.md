# BR-09 · Dependency licences and third-party notices

| Field | Value |
|-------|-------|
| **ID** | BR-09 |
| **Type** | Readiness |
| **Status** | ✅ Done |
| **Phase** | P1 · Code readiness |
| **Estimate** | 0.25 d |
| **Depends on** | — |
| **Related tasks** | SR-18 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Beta-Readiness/sync-beta.py`.

- [x] 1. Scope confirmed (what exists today, what's missing)
- [x] 2. Checklist walked (every item ticked or N/A with a reason)
- [x] 3. Gaps filed as `Items/BI-NNN-*.md` and listed below
- [x] 4. All Blocker and Must items closed (or accepted with a reason)
- [x] 5. Summary and outputs saved, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done.

## Objective

No licence surprises: everything we ship is compatible with a commercial product, and notices are published.

## Checklist

_Not counted in the tracker. Tick when done; write `N/A: reason` when it doesn't apply._

- [x] Licence report for Python and JS dependencies (incl. transitive) — _`make licences-check`: 55 production npm packages (transitive, from package-lock) and 84 Python packages (`requirements.lock` + `requirements-embeddings.lock`; 23 not installed locally checked from the published wheels)_
- [x] Flag copyleft (GPL/AGPL) or unknown licences in shipped code — _none strong. Weak copyleft, fine for unmodified libraries: dramatiq (LGPL-3.0+, server only, not distributed), certifi and tqdm (MPL-2.0). Inter font is OFL-1.1 (allows bundling)_
- [x] Fonts, icons, images, word lists and datasets (password blocklist, disposable domains) licences checked — _Inter OFL-1.1, lucide-react ISC; disposable domains CC0 (source in the file header); password blocklist = zxcvbn lists (MIT) + optional extra list hashed locally; GeoNames CC BY 4.0, credited in the city picker_
- [x] Third-party notices file generated and linked from the app/about page — _`/third-party-notices.txt`, footer link "Open-source licences" (BI-007)_

## Outputs

- `THIRD_PARTY_NOTICES` generated

## Items

| ID | Item | Priority | Status |
|----|------|----------|--------|
| [BI-007](Items/BI-007-licence-report-notices.md) | No licence report, no third-party notices | Must | ✅ Done |

## Summary

No licence problems: everything shipped is permissive or weak copyleft used unmodified. Added the report and a guard (`make licences-check`, in `make check`) and published the notices, linked from the footer (BI-007).

## Acceptance criteria

- [x] Every gap is a BI item with a priority
- [x] No open Blocker items from this task
