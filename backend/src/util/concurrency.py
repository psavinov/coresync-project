"""Optimistic concurrency for updates (I-15.06, plans/15 §15.1): ETags and `If-Match`.

Values, goals and actions carry a `version` counter that every PATCH increments atomically (`$inc`). Its ETag is
`"<version>"` (a document written before I-15.06 has no field and counts as 0). A client that sends
`If-Match: "<version it loaded>"` turns the PATCH into a compare-and-set in the same Mongo update; if another device
changed the item meanwhile the answer is 412 `PRECONDITION_FAILED` with the current `ETag`, and nothing is written.
Without `If-Match` the PATCH applies as before (last write wins), so older clients keep working. `If-Match: *`
means "any version".
"""
import re

from flask import request
from pymongo import ReturnDocument

from util.http import error, not_found

ETAG_RE = re.compile(r'^(?:W/)?"(\d{1,12})"$')


def etag(doc):
    return f'"{int((doc or {}).get("version") or 0)}"'


def expected_versions():
    """None without `If-Match` (or `*`), else the set of versions it names; a malformed value names none."""
    header = request.headers.get("If-Match")
    if header is None or header.strip() == "*":
        return None
    versions = set()
    for part in header.split(","):
        match = ETAG_RE.match(part.strip())
        if match:
            versions.add(int(match.group(1)))
    return versions


def guarded_update(collection, query, update, entity):
    """`find_one_and_update` that bumps `version` and honours `If-Match`. Returns `(before, None)` on success or
    `(None, error_response)`: 404 when the item doesn't exist, 412 (with the current ETag) when it changed."""
    expected = expected_versions()
    filt = dict(query)
    if expected is not None:
        allowed = sorted(expected) + ([None] if 0 in expected else [])     # no field yet = version 0
        filt["version"] = {"$in": allowed}
    before = collection.find_one_and_update(filt, {"$set": update, "$inc": {"version": 1}},
                                            return_document=ReturnDocument.BEFORE)
    if before is not None:
        return before, None
    current = collection.find_one(query, {"version": 1})
    if current is None:
        return None, not_found(entity)
    body, status = error(412, f"This {entity.lower()} was changed on another device. Reload it and try again.",
                         code="PRECONDITION_FAILED")
    return None, (body, status, {"ETag": etag(current)})


def after_update(before, update):
    """The stored document after `guarded_update`: `before` + the update + the bumped version."""
    return {**before, **update, "version": int(before.get("version") or 0) + 1}
