# I-01.02 · Rewrite the English copy into namespaced JSON catalogues

| Field | Value |
|-------|-------|
| **ID** | I-01.02 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 1.5 d |
| **Depends on** | I-01.01 |
| **Source** | [`01-localization.md`](../../01-localization.md) §1.2–1.3 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Inventory strings from the ~30 components, ReportDisplay, landing pages and quotes (keep a checklist per file)
- [x] 2. Write `src/locales/en/{common,auth,canvas,report,settings,landing,errors}.json` with semantic keys, `_short` variants and plural keys
- [x] 3. Apply all wording fixes from the §1.2 table (#1–#35)
- [x] 4. Rewrite the About page as three short paragraphs
- [x] 5. Get a native-speaker review of the EN copy (human reviewer, no tool needed) and apply comments
- [x] 6. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Steps 1–4 done, **waiting on step 5 (native-speaker review of the EN copy)** — that is the only open item; I-01.03 can start in parallel.
- Catalogues: `frontend/coresync/src/locales/en/{common,auth,canvas,report,settings,landing,errors}.json` + `quotes.json` (value/goal/action lists, text + author). Glossary terms applied (Importance, Sub-goal, Minimum/Target/Stretch, Ongoing goal, Log in/Sign up, Report). `_short` keys for targets; i18next plurals (`_one`/`_other`); `{{placeholders}}`.
- Inventory checklist per file: `docs/i18n/en-inventory.md` (use it in I-01.07–09 to tick files as they move to `t()`).
- Quotes (§1.2 #34) left out pending a source: Elvis Presley "Values are like fingerprints", Roy E. Disney "When your values are clear to you…", C.S. Lewis "You are never too old…", Einstein "If you want to live a happy life…", Gandhi "The future depends…", Yeats "Do not wait to strike…", Picasso "Action is the foundational key…". The old JS quote files stay until I-01.17 switches to `quotes.json`.
- Report insight texts follow §1.2 #20–26; plan 2 (report v2) will turn insights into codes with params.
- Tests: `src/__tests__/i18n/enCatalogue.test.js` (key format, plurals, glossary bans, one-sentence help, every §1.2 row → key + proposed text).
- (batch 9): owner signed off the EN copy review (step 5); `docs/i18n/glossary.md` §5 updated. Closed.

## Value

Every user-visible English string becomes short, plain and consistent (fixes the 35 typos and clarity problems listed in §1.2), and lives in reviewable JSON files that translators can start from.

## Scope

**Out (other tasks):**

- Moving components to `t()` (I-01.07 – I-01.09)

## Acceptance criteria

- [x] Every row of the §1.2 fixes table has a corresponding key with the proposed text
- [x] Keys are semantic (`goal.editor.deadline.help`), never English sentences
- [x] EN catalogue reviewed and approved

