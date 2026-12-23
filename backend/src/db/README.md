# Database access

| File | Contents |
|------|----------|
| [`connection.py`](connection.py) | `get_db()`: one MongoDB client per app |
| [`indexes.py`](indexes.py) | Every index, in one place. Migrations create them |
| [`check_indexes.py`](check_indexes.py) | Compares the real indexes with that list: `python -m db.check_indexes [--fix]` |
| [`serializers.py`](serializers.py) | Which profile fields each audience may see |
| [`observability.py`](observability.py) | Metrics about commands and connections, without query contents |
| [`model/`](model/README.md) | The main documents |

A new index needs an entry in `indexes.py` and a migration ([`backend/src/migrations/`](../migrations/README.md)). If an index is missing in production:
[runbook](../../../docs/runbooks/index-failure.md).
