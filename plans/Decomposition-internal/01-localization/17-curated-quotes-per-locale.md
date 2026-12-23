# I-01.17 · Curated, verified motivational quotes per language

| Field | Value |
|-------|-------|
| **ID** | I-01.17 |
| **Type** | Task |
| **Status** | ✅ Done |
| **Estimate** | 1 d |
| **Depends on** | I-01.09 |
| **Source** | [`01-localization.md`](../../01-localization.md) §1.3 Quotes, §1.2 #34 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Verify every EN attribution; drop unverifiable ones
- [x] 2. Build `locales/<lang>/quotes.json` (value/goal/action groups) with published translations and local authors
- [x] 3. Load quotes by active language; lists may differ in length
- [x] 4. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- `locales/ru/quotes.json` and `locales/es/quotes.json` with the same 23 quotes as EN, **our own translations** (owner chose: propose now, review later); author names in the usual local spelling. Loading by language already worked (`util/useQuote.js`, EN fallback per group).
- **Left:** step 1 (verify EN attributions) and swapping in published translations / local authors where a reviewer finds better ones — the acceptance "no quote without a verified attribution" is not met yet.
- Owner approved the RU/ES quote translations. Still open: step 1 (verify EN attributions).
- (later): step 1 done. Of the 23 quotes only 5 could be traced to a primary source (Einstein, Pavlina, Ziglar "goal properly set", Mays, FDR); 18 dropped (unsourced on quote sites only, or known misattributions: Emerson "To be yourself", Confucius "moves a mountain", Ziglar/Les Brown "great to start"…). Added 10 well-sourced ones (Frankl, Thoreau ×2, Socrates/Plato, Seneca ×2, Coelho, Franklin, Dillard, Lao Tzu) so each group has 5. Sources and the drop list: `docs/i18n/quotes-sources.md`. EN/RU/ES carry the same quotes in the same order (`enCatalogue.test.js` checks lengths, the sources doc and banned misattributions). Mays EN text corrected to "no goal to reach".
- **Left:** step 2 — owner read-through of the RU/ES text of the 10 new quotes (usual published translations for Frankl/Coelho/Seneca/Lao Tzu/Plato, ours for Thoreau/Franklin/Dillard); then tick steps 2 and 4 and close.
- (batch 9): owner signed off the RU/ES text of the quotes, including the 10 new ones (step 2); glossary §5 updated. Closed.

## Value

Quotes feel native and trustworthy in each language instead of being machine-translated or misattributed.

## Acceptance criteria

- [x] No quote without a verified attribution
- [x] Quotes switch with the language

