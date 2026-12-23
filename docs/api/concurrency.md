# ETags and If-Match for updates (I-15.06)

Values, goals and actions have a `version` (0 when created; documents from before I-15.06 count as 0). Every
`PATCH` bumps it, and so does the goal `achieved` cascade for the children it changes. The PATCH response carries
`ETag: "<version>"`; list and create responses include `version` in each item.

Send `If-Match: "<version you loaded>"` with a `PATCH` to make it conditional:

| Situation | Answer |
|-----------|--------|
| Version matches (or `If-Match: *`, or a list containing it, `W/` allowed) | 200, new `ETag` |
| Another device saved first | 412 `PRECONDITION_FAILED`, `ETag` = current version, nothing written |
| No `If-Match` | applied as before (last write wins), for older clients |
| Item missing | 404 `NOT_FOUND` |

The check and the write are one Mongo update (`util/concurrency.guarded_update`), so two concurrent PATCHes can't
both pass. Clients can't set `version`. Archive/restore and reordering (`position`) don't bump it: they don't
overwrite fields a user edits.

## Web app

`CanvasContext` sends the loaded item's `versionTag(item)` with every value/goal/action update. On 412 it rolls the
optimistic change back, forwards the error (toast) and asks "Changed on another device — Reload?" (`errors:conflict.*`);
Reload refetches the canvas. A second edit of the same item while the first is still in flight goes without
`If-Match`: the client's own edits never conflict with each other.
