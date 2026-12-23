# 3. Values / goals / actions suggestions engine

**Status:** implemented · [tracker](Decomposition-internal/PROGRESS.md)

The text below is the original plan. "Today" and "current" describe the app before it was implemented.

> **Third-party services policy:** in-house and self-hosted open-source options are the default in this plan. Paid, free-tier or cloud services mentioned here are **last-resort alternatives only**: there's no need to implement them without the author's explicit consent. (Exceptions: the deployment platform choice in plan 0 §5, and Stripe for payments.)

## 3.1 Current state

| Piece | Today |
|-------|-------|
| Value catalogue | Collection `default_values`, 49 docs seeded from `default_values.json`: `{_id, system_name, title, description, keywords}`. **English only.** |
| API | `GET /default_values` (public): returns everything |
| FE | `ValueEditor` typeahead over title + description; `MyCoreSync` links a user's value to its catalogue entry **by matching the English title**, which breaks as soon as titles are localized or renamed |
| Extra list | `docs/values_examples.json`: **not actually JSON**. It's a JS module (`export const AVAILABLE_VALUES = {...}`) with `en` and `ru` lists of 137 values (`{id, label}`), no descriptions, no Spanish |
| Overlap | 31 values appear in both lists; 18 exist only in `default_values` (friendship, purpose, courage, empathy, resilience …) and 106 only in the examples. **Union ≈ 155 values.** Some example entries are adjectives or business terms ("customer focus", "profitability", "neat", "approachable") that don't suit personal life values; curate them to ~120 |
| Goals / actions | No suggestions at all |

## 3.2 Should "DefaultValue" become its own entity?

**Yes, but as a catalogue *template*, not as a user-facing "default value" type.** Today a user value copies the template's title and loses the link. Proposed:

- A **`value_templates`** collection replaces `default_values`, keyed by a stable slug (`_id: "family"`), with **localized fields per language**.
- A user `Value` gets an optional `template_key` (`"family"`). The title is still stored on the user value (copied in the user's language, and renamable), but the **link is by key**. Localized descriptions, suggested goals and matching (plan 6) all work regardless of the user's language or edits.
- The same pattern applies to **`goal_templates`** and **`action_templates`**. A goal or action created from a suggestion stores `template_id`. That powers analytics (which suggestions get accepted) and later "people with similar goals" (plan 6).

## 3.3 Data model

```text
value_templates {
  _id: "family",                         # stable slug, never translated
  category: "relationships",             # relationships | health | growth | career | finance | community | spirit | fun
  i18n: {
    en: { title: "Family", description: "The bond of love and support with the people closest to you.", keywords: ["kinship","home","parents","children"] },
    ru: { title: "Семья", description: "…", keywords: […] },
    es: { title: "Familia", description: "…", keywords: […] }
  },
  suggested_color: "#e76f51",
  popularity: 0,                         # updated from acceptance stats
  active: true, version: 3, updated_at
}

goal_templates {
  _id: "family.weekly-family-dinner",
  value_keys: ["family", "relationships"],    # many-to-many: a goal can serve several values
  horizon: "ongoing" | "1y" | "3m",           # suggests deadline or not
  default_weight: 3,
  i18n: { en: { title: "Have a weekly family dinner",
                min: "Once a month", mid: "Every other week", max: "Every week, phones away" }, ru: {…}, es: {…} },
  tags: ["habit"], popularity, active, version
}

action_templates {
  _id: "family.weekly-family-dinner.plan-menu",
  goal_template_ids: ["family.weekly-family-dinner"],
  target_level: "min" | "mid" | "max",
  repeat_rule: "weekly" | null, duration_minutes: 30,
  i18n: { en: { summary: "Pick a date and invite everyone" }, ru: {…}, es: {…} },
  popularity, active, version
}

suggestion_events { user_id, kind: value|goal|action, template_id, event: shown|accepted|dismissed, lang, at }   # TTL 180 d
```

Validation rules (enforced by the import script and admin API): every template has `en`, `ru` and `es`; title ≤ 60 chars (value ≤ 30) so it fits cards (plan 1 §1.4); targets ≤ 120; summary ≤ 120; ids are lowercase slugs; references resolve.

## 3.4 Content

### Volume
- Values: **~120** curated (union of both lists minus non-life values).
- Goals: **10 per value** → ~1,200 entries, fewer after de-duplicating shared goals (e.g. "Walk 10,000 steps a day" serves *Health* and *Energy*): **≈ 900 goal templates**.
- Actions: **5 per goal** (spread over the min/target/stretch levels) → **≈ 4,500 action templates**.
- × 3 languages ≈ **20k strings**.

### Production pipeline (not runtime AI)
1. Content lives in the repo as YAML, one file per value: `content/suggestions/<category>/<value>.yaml` (value + its 10 goals + 5 actions each). It's easy to review in PRs.
2. **Drafts (in-house, default)**: the team writes the EN content from the plan 1 style guide and a per-value template (10 goals spread over goal types: habit, milestone, relationship, learning, health or finance safety; measurable targets; no medical or financial advice), reusing existing catalogue descriptions. Native speakers then translate. *Last resort, only with the author's explicit consent:* draft with an AI model (preferably a self-hosted open-weight model, see plan 16 §16.3; a hosted LLM API only after that), with a human editing every line.
3. **Translations**: RU and ES drafted from the *approved* EN, then reviewed by native speakers (meaning-first, length-checked against the fit rules in plan 1).
4. `scripts/import_suggestions.py`: validates the schema, lengths and references; upserts idempotently; bumps `version`; deactivates removed ids (never deletes them, so user links stay valid). Runs in CI (dry run) and on deploy.
5. **Rollout by tiers**: wave 1 is the 40 most popular values fully done (10/5). Wave 2 gives the remaining values 5 goals × 3 actions. Wave 3 completes everything.

Optional later premium feature (plan 7 flag `suggestions.ai`): "Suggest something for *my* goal" through plan 16, following its order of preference (in-house rule engine → self-hosted model → hosted LLM only with the author's consent).

### Sample: Family (EN), 10 goals

| # | Goal | Min | Target | Stretch |
|---|------|-----|--------|---------|
| 1 | Have a weekly family dinner | Once a month | Every other week | Every week, phones away |
| 2 | Call my parents regularly | Once a month | Every week | Every week + a visit each quarter |
| 3 | Plan a family trip | A day trip this year | A weekend away | A week-long holiday |
| 4 | Be present with my kids | 15 min of focused play a day | 30 min a day | 1 h a day + a weekly activity together |
| 5 | Keep family traditions alive | Celebrate the main holidays | Add one new tradition | Create a family photo book every year |
| 6 | Share household chores fairly | Agree on a split | Follow it most weeks | Review it together monthly |
| 7 | Reconnect with relatives | Message one relative a month | Meet one relative a quarter | Organise a family reunion |
| 8 | Document our family history | Collect old photos | Record grandparents' stories | Build a family tree |
| 9 | Have a monthly date night | Every two months | Every month | Every month + a weekend trip a year |
| 10 | Build a family emergency fund | 1 month of expenses | 3 months | 6 months |

Five actions for goal 1 ("Have a weekly family dinner"):

| Level | Action | Repeat |
|-------|--------|--------|
| min | Pick a date and invite everyone | monthly |
| min | Put the dinner in the shared calendar | monthly |
| target | Plan the menu together | every 2 weeks |
| target | Leave phones in a basket during dinner | weekly |
| stretch | Take turns choosing a conversation topic | weekly |

Same goal in RU / ES (style reference):
- RU: «Ужинать всей семьёй раз в неделю» · Минимум: «Раз в месяц» · Норма: «Раз в две недели» · Максимум: «Каждую неделю, без телефонов». Action: «Выбрать дату и пригласить всех».
- ES: «Cenar en familia cada semana» · Mínimo: «Una vez al mes» · Esperado: «Cada dos semanas» · Máximo: «Cada semana, sin móviles». Action: «Elegir una fecha e invitar a todos».

### Sample: Health (EN), 10 goals
Walk 8,000 steps a day · Sleep 7+ hours a night · Exercise 3 times a week · Drink 2 L of water a day · Eat vegetables with every meal · Run a 10 km race · Get an annual check-up · Cut down on sugar · Stretch for 10 minutes every morning · Spend an hour outdoors every day.
(Targets avoid medical claims, and the UI says "not medical advice" where relevant.)

## 3.5 Backend

```text
suggestions/
  models.py         # Pydantic templates + i18n validation
  repository.py     # cached reads (in-process LRU, invalidated by catalog version)
  ranking.py        # ordering logic
  controller.py     # Blueprint
scripts/import_suggestions.py
```

| Endpoint | Auth | Description |
|----------|------|-------------|
| `GET /suggestions/values?lang=&q=&category=` | public | Localized catalogue with search over title, description and keywords in the requested language, plus the EN fallback. `ETag` + `Cache-Control: max-age=3600` |
| `GET /suggestions/values/{key}?lang=` | public | One template (for description tooltips) |
| `GET /users/{id}/suggestions/goals?value_id=&lang=&limit=10` | user | For the user's value: uses `template_key`, or maps a **custom value** to the nearest templates (keyword overlap in any language; later **in-house embeddings** from a small open-source multilingual sentence model, e.g. `paraphrase-multilingual-MiniLM-L12-v2`, run locally in the worker with no external API). Excludes goals the user already has (`template_id`, or a fuzzy title match) |
| `GET /users/{id}/suggestions/actions?goal_id=&level=&lang=&limit=5` | user | For a goal: by `template_id`, or by the goal's value templates; prefers the requested target level |
| `POST /users/{id}/suggestions/events` | user | `shown / accepted / dismissed` batches for ranking |
| `GET/POST/PUT/DELETE /admin/suggestions/...` | admin (plan 7) | Catalogue management + import trigger |

**Ranking v1**: not already used → matches the requested level/horizon → popularity (acceptance rate, Bayesian-smoothed) → editorial order. **v2**: personalised (users with similar values accepted X; ties into the plan 6 matching vectors).

Create endpoints accept optional `template_key` / `template_id`, validated to exist and be active. Existing create logic is otherwise unchanged.

**RBAC (plan 7)**: features `suggestions.values` (all roles), `suggestions.goals`, `suggestions.actions` (configurable), with an optional daily limit such as `suggestions.requests_per_day`.

## 3.6 Frontend

- **Value editor**: a catalogue grid of chips grouped by category, with search (localized), the description on hover/tap, and selected values marked. "Add your own" stays.
- **Goal editor**: an "Need inspiration?" panel showing 10 suggestions for the current value. One click prefills the title, min/target/stretch, suggested importance and the deadline toggle (from `horizon`); the user can edit before saving. "Show more" / "Not relevant" (dismiss).
- **Actions**: on each target row and in the Actions dialog, show "Suggested actions (5)" with a one-click *Add* that pre-fills the summary and repeat rule. Bulk "Add all 3 minimum actions".
- **Empty states and onboarding** (plan 4): pick 3–5 values → pick 1–2 goals per value → accept suggested actions. Target: a meaningful setup in under 3 minutes.
- **Localization**: the UI language decides `lang`. User-entered or renamed titles are never translated; catalogue descriptions follow the UI language through `template_key`.
- `suggestionsApi` uses the shared client; cache per language in memory (TanStack Query later).

## 3.7 Migration

1. Fix `docs/values_examples.json` (strip `export const …`, so it's real JSON), merge it with `default_values.json`, curate to ~120 values, and add ES plus descriptions in RU/ES. Output: the YAML files.
2. Create `value_templates` from them. Keep `GET /default_values` as a deprecated alias (returns EN `{_id, title, description}`) for one release.
3. Backfill `values.template_key`: case-insensitive match of the user value's title against all language titles of the templates; unmatched values stay custom.
4. FE: replace the title-matching in `MyCoreSync` with `template_key`.
5. Drop `default_values` after the alias period.

## 3.8 Testing
- Import script: schema, languages, length limits, references and idempotency (run twice, no diff).
- API: language fallback, search per language, exclusion of already-used suggestions, mapping custom values, RBAC gating, caching headers.
- FE: suggestion panels prefill correctly, dismiss works, empty states and the onboarding wizard work, and keyboard accessibility.

## 3.9 Phases & estimates

| Phase | Scope | Est. |
|-------|-------|------|
| 1 | Data model, import script, `value_templates` migration + `template_key` backfill, values API (+ alias) | 3 d |
| 2 | Goal and action suggestion APIs, ranking v1, events, admin CRUD | 3 d |
| 3 | FE: catalogue grid, goal/action suggestion panels, empty states | 4 d |
| 4 | Onboarding wizard (with plan 4) | 2 d |
| 5 | Content wave 1: 40 values × 10 goals × 5 actions, EN reviewed + RU/ES reviewed | ~8–10 d content work (editor + 2 native reviewers), parallel to dev |
| 6 | Content waves 2–3, popularity ranking tuning | ongoing |
| **Dev total** | | **≈ 12 dev-days** + content effort |

**Success metrics**: share of new users with ≥ 3 values, ≥ 1 goal with targets and ≥ 1 action within the first session; suggestion acceptance rate per type; time to first action.
