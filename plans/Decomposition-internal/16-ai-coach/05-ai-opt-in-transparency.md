# I-16.05 · AI opt-in and transparency labels

| Field | Value |
|-------|-------|
| **ID** | I-16.05 |
| **Type** | Story |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-16.01, I-05.14 |
| **Source** | [`16-ai-coach.md`](../../16-ai-coach.md) §16.2, §16.4 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. Settings toggle with explanation
- [x] 2. Label component on every AI output
- [x] 3. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. Consent kind `ai_suggestions` (version YYYY-MM) → `users.ai_opt_in` (User model default False); withdrawing drops the user's `ai_cache`. `ai.access.check` order: kill switch → opt-in (403 `AI_OPT_IN_REQUIRED`, also for jobs) → quota.
- SPA: `components/ai/AiSettings.js` (Settings › Social & privacy, autosaves, data-use text, Free → UpgradePrompt `ai.requests_per_day` limit 0, kill-switch note), `AiLabel` ("AI suggestion" `<details>` disclosure), `AiResult` (draft → label + children; `resources` → calm support card). Strings: `common:ai.*`, `settings:privacy.ai_*`, `errors:AI_OPT_IN_REQUIRED`.
- Tests: `test_ai_access.py` (+2), `aiSettings.test.js` (7). Docs: `docs/ai/README.md` (Opt-in and transparency, incl. the privacy-policy/RoPA wording to add; the legal texts aren't in this repo).

## Value

Users choose to use AI suggestions, know what data is used, and always see "AI suggestion" labels (EU AI Act).

## Acceptance criteria

- [x] Off by default; easy to turn off

