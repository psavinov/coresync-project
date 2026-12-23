# I-01.01 · EN glossary and tone guide

| Field | Value |
|-------|-------|
| **ID** | I-01.01 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | — |
| **Source** | [`01-localization.md`](../../01-localization.md) §1.2 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Create `docs/i18n/glossary.md` with the EN/RU/ES glossary table from §1.2
- [x] 2. Add tone rules: short, second person, verbs on buttons, one idea per sentence, RU «вы», ES «tú», no flags for languages
- [x] 3. List the open decision on gender-neutral Spanish greeting for the native reviewer
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. Glossary: `docs/i18n/glossary.md` (core terms + "don't use" list, short forms, related UI terms from §1.4, tone rules, RU/ES specifics, examples, open decisions). Linked from `frontend/coresync/README.md` ("Wording and translations").
- Open for native reviewers (tracked in glossary §4): ES gender-neutral greeting; gendered adjectives addressing the user (e.g. "satisfecho").

## Value

One agreed vocabulary (Value, Goal, Sub-goal, Action, Importance, Minimum/Target/Stretch, Ongoing goal) and tone rules stop the UI from using three words for one idea, and give translators a reference before any string is written.

## Acceptance criteria

- [x] Glossary covers every concept in §1.2 in all three languages
- [x] Tone guide is linked from the frontend README

