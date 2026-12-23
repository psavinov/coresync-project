# Data import

Imports values, goals and habits from CSV or JSON: first a preview, then the import itself.

| File | Contents |
|------|----------|
| [`parser.py`](parser.py) | Turns every supported format into the same rows |
| [`service.py`](service.py) | Checks each row, plans the result and saves it |
| [`controller.py`](controller.py) | `/users/<id>/import` |

Example files that users can download: [`templates/coresync.csv`](templates/coresync.csv), [`templates/coresync.json`](templates/coresync.json), [`templates/habits.csv`](templates/habits.csv).
Format and limits: [import](../../../docs/api/import.md).
