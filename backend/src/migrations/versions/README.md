# Migration files

One module per database change, `NNNN_description.py`, applied in order of the number. Each has `up(db)` and, where it makes
sense, `down(db)` for development.

- Take the next free number; numbers must be unique.
- **Never edit a migration that has been released**: write a new one.
- Make it safe to run on a large collection and to repeat after a crash.
- Create indexes from the definitions in [`backend/src/db/indexes.py`](../../db/indexes.py).

How to run them: [`backend/src/migrations/`](../README.md).
