# B-072 · Social & privacy: "Languages you can chat in" has no flags

| Field | Value |
|-------|-------|
| **ID** | B-072 |
| **Type** | Bug |
| **Status** | ✅ Done |
| **Severity** | S4 Trivial |
| **Area** | Frontend · settings social (chat languages group) |
| **Found in** | /settings/social (SOC-014) |
| **Related tasks** |  |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/Bugs/sync-bugs.py`.

- [x] 1. Reproduce locally
- [x] 2. Fix
- [x] 3. Regression test
- [x] 4. Verified, docs/plans updated, bug marked ✅

### Resume notes

- Found by the automated test-plan run (Playwright against the `coresync-e2e` stack).
- Closed: not an app bug. Flags were added to the chat languages (3866219, I-05.17) via the shared FlagLabel: an aria-hidden emoji span before each name, so accessible names are unchanged. The spec looked for img/svg/[class*=flag]. Spec now counts the aria-hidden regional-indicator spans (one per checkbox, 13) and saves a screenshot. Re-running it exposed B-082 (autosave lost on a reload within 0.5 s); the spec waits for the save before reloading. SOC-011..014/022/024 passes.


## Description

The plan says each language in "Languages you can chat in" has a small flag. The checkboxes show only the names; the flag helper (`LANGUAGE_FLAGS` in `components/LanguageSelector.js`) is used only by the app-language menu.

## Steps to reproduce

1. Settings › Social & privacy.
2. Look at "Languages you can chat in".

## Expected

Each language has a small flag (decorative, `aria-hidden`), as in the header language menu (SOC-014).

## Actual

13 checkboxes with text only.

## Analysis

Reuse the flag-plus-name helper from `LanguageSelector.js`, adding flags for the extra languages (fr, de, it, pt, uk, pl, tr, ar, he, zh). Keep the accessible name the language name.

## Acceptance criteria

- [x] Every chat language shows a flag
- [x] Accessible names unchanged
