# Import goals and habits (I-15.14)

Settings › Security › **Import goals and habits**: pick a CSV or JSON file, review the preview row by row, then
confirm. Nothing is saved before the confirmation. Invalid rows are listed with the reason and skipped, and the valid
rows are imported. Things the user already has (same title, case-insensitive) are reused or skipped, so importing
the same file twice adds nothing.

## Formats (auto-detected)

| Format | Recognised by | Rows become |
|--------|---------------|-------------|
| `coresync_csv` | a `value` column | `value,value_weight,goal,goal_weight,min,mid,max,deadline,action,repeat,level`; only `value` is required. A row adds the value, a goal under it and an action under that goal. |
| `coresync_json` | starts with `{` / `[` | `{"values": [{"title", "weight", "goals": [{"title", "weight", "min", "mid", "max", "deadline", "actions": [{"summary", "repeat", "level"}]}]}]}`; rows are reported by path (`values[0].goals[1]`). |
| `habits_csv` | a `habit` column | `habit,frequency[,value]`: each habit becomes a goal with one repeating action; the value defaults to `group` ("Habits"). |
| `loop_csv` | `NumRepetitions` + `Interval` | Loop Habit Tracker's `Habits.csv`: like `habits_csv`; `Question` becomes the goal's minimum; the frequency comes from repetitions per interval (≥ ½ a day → daily, ≥ 1 a week → weekly, ≥ 1 in 2 weeks → bi-weekly, ≥ 1 a month → monthly, else yearly). |

CSV: comma, semicolon or tab separated, UTF-8 (a BOM is fine). Limits: 1 MB, 500 rows.
Values: weights are 1–5 (default 3); `deadline` is `YYYY-MM-DD`; `repeat` is daily / weekly / bi-weekly / monthly /
yearly (also "every day", "ежедневно", "semanal"…; empty means one-off); `level` is min / mid / max (or minimum /
target / stretch, default min). Repeating actions start today. New values get colours from a fixed palette and go
last in the user's order. The plan's `values.max` applies, and rows over the limit get `VALUES_LIMIT`.

Templates (public): `GET /api/v1/import/templates/{coresync.csv | coresync.json | habits.csv}`.

## API

`POST /api/v1/users/<id>/import/preview` with `{content, format?, group?}`:

```json
{"format": "coresync_csv",
 "summary": {"rows": 8, "values": 2, "goals": 2, "actions": 3, "existing": 0, "invalid": 5},
 "rows": [{"row": "2", "value": "Health", "goal": "Run a 10 km race", "action": "Run three times a week",
           "repeat": "weekly", "status": "new", "creates": ["value", "goal", "action"], "errors": []},
          {"row": "8", "status": "invalid", "errors": [{"field": "repeat", "code": "BAD_REPEAT"}], …}]}
```

`POST /api/v1/users/<id>/import` takes the same body and returns 201 with the same shape plus
`created: {values, goals, actions}` (ids). It's `Idempotency-Key`-aware, and it validates again against the
current data rather than trusting a previous preview.

Row error codes: `REQUIRED`, `TOO_LONG`, `INVALID_TEXT`, `BAD_WEIGHT`, `BAD_DATE`, `BAD_REPEAT`, `BAD_LEVEL`,
`ACTION_WITHOUT_GOAL`, `VALUES_LIMIT`. File errors (400): `UNKNOWN_FORMAT`, `INVALID_JSON`, `MISSING_COLUMN`,
`EMPTY_FILE`, `FILE_TOO_LARGE`, `TOO_MANY_ROWS`. Analytics: `data_imported` (format and counts only).

Code: `backend/src/data_import/` (parser.py, service.py, controller.py, templates/);
`frontend/coresync/src/components/ImportData.js`.
