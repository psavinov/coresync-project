# Suggestions content (plans/03)

One YAML file per value: `content/suggestions/<category>/<value-slug>.yaml`. Categories: relationships, health,
growth, career, finance, community, spirit, fun (the same eight the app has icons for).

```yaml
value:
  id: family                      # stable slug, never translated or renamed (user links depend on it)
  category: relationships         # must match the folder
  suggested_color: '#e76f51'
  i18n:
    en: {title: Family, description: One plain sentence., keywords: [kinship, home]}
    # ru: {...}, es: {...}          # added by translators; title ≤ 30, description ≤ 200
translations_pending:              # notes for translators; removed once a language is complete
  ru: {title: Семья, status: draft title, needs description, keywords and review}
  es: {status: missing}
goals:                             # content waves (I-03.15): 10 per value
  - id: family.weekly-dinner        # <value>.<goal-slug>
    value_keys: [family]            # a goal can serve several values
    horizon: ongoing                # ongoing | 1y | 3m
    default_weight: 3
    i18n: {en: {title: Have a weekly family dinner, min: Once a month, mid: Every other week, max: Every week, phones away}}
    actions:                        # 5 per goal, nested here; goal id is filled in automatically
      - id: family.weekly-dinner.plan-menu
        target_level: mid           # min | mid | max
        repeat_rule: bi-weekly      # daily | weekly | bi-weekly | monthly | yearly | null
        i18n: {en: {summary: Plan the menu together}}
```

Rules (checked by `backend/src/suggestions/models.py` and by `backend/test/test_suggestion_content.py`): lowercase slug ids, `en` always
present, every language present before publishing (drafts may be EN-only), goal title ≤ 60, targets and action
summaries ≤ 120, references resolve, value titles unique per language. Write EN with `docs/i18n/glossary.md`.

The 120 values were curated in I-03.01 from `docs/values_examples.json` and `default_values.json`: duplicates and
adjective variants merged (friendly → Friendship, fearless/daring → Courage, …), work-only or non-life values dropped
(profitability, customer focus, synergy, neat, efficient, effective, clever, brilliance, approachable, informal,
real, universal, vital, unique, warm, cheerful, …).
