"""Database migrations (plans/11 I-12.06).

    cd backend/src
    python -m migrations status
    python -m migrations upgrade

Each migration is a module in `migrations/versions/` named `NNNN_description.py`
with `up(db)` and optionally `down(db)`. See README.md for the rules.
"""
from migrations.runner import MigrationRunner, discover, pending_migrations  # noqa: F401
