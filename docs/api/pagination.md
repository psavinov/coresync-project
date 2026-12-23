# Pagination (I-15.04)

List endpoints under `/api/v1` answer with one envelope:

```json
{"items": [...], "next_cursor": "WyIyMDI0LTAxLTAxVDAwOjAwOjAwIiwiZzEiXQ"}
```

Ask for the next page with `?cursor=<next_cursor>` (keep the other parameters); `next_cursor: null` means it was the
last page. `?limit=` sets the page size (default 50, at most 200). The cursor is opaque: don't build or parse it. A
malformed one is `400 INVALID_CURSOR`.

| Endpoint | Order | Notes |
|----------|-------|-------|
| `GET /users/<id>/values` | the user's order (position, weight, title) | `?all=true`: every item in one response (the canvas); `?archived=true` includes archived |
| `GET /users/<id>/goals` | oldest first | `?all=true`, `?archived=true` |
| `GET /users/<id>/actions` | oldest first | `?all=true`, `?archived=true` |
| `GET /users/<id>/reports` | newest first | default limit 10, at most 50; `before=<ISO time>` still works |
| `GET /users/<id>/inbox` | newest first | default limit 20, at most 100, `?unread=true`; `before` / `next_before` are the older names of `cursor` / `next_cursor` |
| `GET /social/conversations/<id>/messages` | newest first | its own `before` / `next_before` (message ids), unchanged |

Cursors are keyset cursors: the last item's sort key plus its id (`backend/src/util/pagination.py`). A page never
"skips N", so inserts and deletes while a client pages don't shift it: nothing appears twice, nothing that existed is
skipped, and an item created before the cursor position isn't on later pages (re-read from the start to see it).

The old, unversioned paths (I-15.01 aliases) keep their previous shapes: bare arrays for values, goals, actions and
reports.
