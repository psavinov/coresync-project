# Backend tests

The pytest suite. It needs no services: MongoDB is replaced by an in-memory mongomock per test, and settings come from
the test environment, never from `backend/.env`.

```sh
cd backend
.venv/bin/python -m pytest -q                          # everything (about 3 minutes)
.venv/bin/python -m pytest -q test/test_web_push.py    # one file
```

A few tests are skipped unless a real service is configured (`MONGO_TEST_URI`, `STORAGE_TEST_ENDPOINT`, `MAILPIT_URL`);
the skip message says what to set.

| Path | Contents |
|------|----------|
| `test_*.py` | Tests, named after the feature or module they cover |
| [`conftest.py`](conftest.py) | Shared fixtures: app, client, database, users, logged-in headers |
| [`helpers.py`](helpers.py) | Small helpers, and `known_bug()` for tests that fail until a bug is fixed |
| [`ai_fixtures.py`](ai_fixtures.py) | Planning data for the AI tests |
| [`contract_plugin.py`](contract_plugin.py) | Optional: `API_CONTRACT=record` or `check` records or compares every API response |

Next to them are recorded API responses, snapshots of every rendered email and of the job catalogue, and small sample
data sets. If a snapshot test fails after an intended change, update the snapshot in the same commit.

Tests that guard rules rather than features: [`test_authz_matrix.py`](test_authz_matrix.py) (who may call each route),
[`test_metric_cardinality.py`](test_metric_cardinality.py) (no user data in metrics) and [`test_deletion_completeness.py`](test_deletion_completeness.py) (account deletion covers every
collection).
