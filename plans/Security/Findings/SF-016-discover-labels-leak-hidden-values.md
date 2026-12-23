# SF-016 · Discover `labels.values` named shared values of candidates who hide their values

| Field | Value |
|-------|-------|
| **ID** | SF-016 |
| **Type** | Privacy finding |
| **Status** | ✅ Fixed |
| **Severity** | Low |
| **Fix now** | —: closed |
| **Area** | Backend · social / Privacy · special-category inference |
| **Found in** | SR-12 (manual + PoC) |
| **Reference** | LINDDUN (Identifiability / Disclosure), GDPR Art. 9 & 25, CWE-359 |
| **Related tasks** | SR-12, I-06.07, I-06.09 |
| **Owner** | Claude (review pass) |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Fixed · ⚪ Accepted (risk accepted / false positive, with rationale below). Tick each step when it's finished and merged locally; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Confirmed (PoC / failing test / config evidence)
- [x] 2. Fix (or decision recorded for ⚪)
- [x] 3. Regression test
- [x] 4. Retested, docs/plans updated (ASVS sheet, RoPA, threat model as relevant), finding closed

### Resume notes

- Fixed in `backend/src/social/discover.py` (commit `[SF-016]`); test
  `test_social_discover.py::test_labels_name_only_values_a_card_shows`.

## Description

`GET /social/matches` hides a candidate's values from the card and from "why you match" when the candidate turned
`social.show.values` off, but `_page()` still added every row's `shared.values` to the page-level `labels.values`
dictionary. The response therefore named which of the viewer's values the hidden candidates share.

## Impact

A signed-in, social-eligible viewer learns values (special-category risk: religion, health, family) that a
candidate chose not to show. Cards are anonymous (per-viewer alias, no id) and labels are page-level, so attribution
needs a page where only one card hides values or differencing across pages; matching itself already implies ≥ 2
shared top values. Likelihood medium × impact low → Low.

## Steps to reproduce / evidence

PoC (mongomock test): viewer + 3 candidates with the same 3 values, all with `show.values = false` →
`labels.values == {"family": "Family", "health": "Health", "growth": "Growth"}` although no card has `top_values` or
a `values` part in `why`. After the fix: `{}`.

## Expected

Labels only for value keys the response actually shows (cards' `top_values`, `why` parts).

## Analysis

`social/discover.py::_page` used `row["shared"]["values"]` for labels instead of the filtered `why` parts. Fix: label
keys come from `card["top_values"]` and the `values` parts of `card["why"]` only. The SPA (`Discover.js`) uses labels
only to render those two fields, so nothing visible changes. Checked other uses of `shared`: `_why` already filters by
card visibility; contacts use `contact_view` (consented reveal).

## Acceptance criteria

- [x] All candidates hide values → `labels.values` empty; a candidate who shows them still gets labels (test)
