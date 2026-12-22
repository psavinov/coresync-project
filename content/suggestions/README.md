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

Voice (I-03.20, tested): an accepted idea becomes the user's own goal or action, so titles, targets and summaries speak
as the user, never to them: "Write where **I** want to be", "Plan **my** week" (use "we/our" for couple or group
actions), not "your". RU: first person or impersonal («Записать, где хочу быть», «удалось пережить»), never «вы/ваш»
or «ты». ES: first person («Escribir dónde quiero estar», «mi», «me»), never «tú/tu/te» or vosotros. Prefer
gender-neutral wording in RU/ES (no «я был готов», «listo», «seguro»). Quoted speech ('you've changed my mind') is fine.

The 120 values were curated in I-03.01 from `docs/values_examples.json` and `default_values.json`: duplicates and
adjective variants merged (friendly → Friendship, fearless/daring → Courage, …), work-only or non-life values dropped
(profitability, customer focus, synergy, neat, efficient, effective, clever, brilliance, approachable, informal,
real, universal, vital, unique, warm, cheerful, …).

## Editing without a deploy (admin API, I-03.14)

Staff can fix a live template through `/api/v1/admin/suggestions/<values|goals|actions>[/<id>]` (GET / POST / PUT;
DELETE deactivates) and run this importer with `POST /api/v1/admin/suggestions/import` (`{"dry_run": true}` first).
The API validates exactly like the importer (whole catalogue, en/ru/es, references, unique titles) and every change
is audited (`suggestion.*`). **These files remain the source of truth:** the next import puts the files' version
back and deactivates templates that exist only in the database, so copy an API fix into the YAML as well.
Code and endpoint table: `backend/src/suggestions/admin_controller.py`.
