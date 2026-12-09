"""Cursor (keyset) pagination for list endpoints (I-15.04, plans/15).

    GET …?limit=50&cursor=<opaque>   → {"items": [...], "next_cursor": "<opaque>" | null}
    GET …?all=true                    → {"items": [every item], "next_cursor": null}   (values, goals, actions: canvas)

The cursor is the last item's sort key (the sort fields plus `_id`, which breaks ties), base64url-encoded JSON. The
next page asks for items strictly after it in the sort order, never "skip N", so items inserted or deleted while a
client pages never shift the pages: nothing is repeated, nothing that existed is skipped, and an item inserted
before the cursor simply isn't on later pages. Missing or null sort fields order first (as in MongoDB).

`limit` defaults to 50, at most 200. A malformed cursor is 400 INVALID_CURSOR. On the old, unversioned paths
(`g.legacy_api_path`, I-15.01) the endpoints keep their previous response shape; see `legacy_request()`.
"""
import base64
import datetime as dt
import json

from flask import Response, abort, g, request

DEFAULT_LIMIT = 50
MAX_LIMIT = 200


class InvalidCursor(ValueError):
    pass


def legacy_request():
    """True on an old path (I-15.01 alias): answer in the pre-v1 shape so cached SPA builds keep working."""
    return bool(getattr(g, "legacy_api_path", False))


def wants_all():
    return request.args.get("all", "").lower() in ("1", "true", "yes")


def page_limit(default=DEFAULT_LIMIT, maximum=MAX_LIMIT):
    try:
        return max(1, min(int(request.args.get("limit", default)), maximum))
    except ValueError:
        return default


def offset_page(maximum=MAX_LIMIT, offset_param="offset"):
    """`(limit, offset)` of an offset-paged admin list; any unparsable value falls back to (DEFAULT_LIMIT, 0)."""
    try:
        limit = max(1, min(int(request.args.get("limit", DEFAULT_LIMIT)), maximum))
        return limit, max(0, int(request.args.get(offset_param, 0)))
    except ValueError:
        return DEFAULT_LIMIT, 0


def _encode_value(value):
    return {"$d": value.isoformat()} if isinstance(value, dt.datetime) else value


def _decode_value(value):
    if isinstance(value, dict):
        if set(value) != {"$d"}:
            raise InvalidCursor("bad value")
        return dt.datetime.fromisoformat(value["$d"])
    return value


def encode_cursor(doc, sort):
    values = []
    for field, _ in sort:
        value = doc
        for part in field.split("."):
            value = value.get(part) if isinstance(value, dict) else None
        values.append(_encode_value(value))
    return base64.urlsafe_b64encode(json.dumps(values, separators=(",", ":")).encode()).rstrip(b"=").decode()


def decode_cursor(cursor, sort):
    try:
        values = json.loads(base64.urlsafe_b64decode(cursor + "=" * (-len(cursor) % 4)))
        if not isinstance(values, list) or len(values) != len(sort):
            raise InvalidCursor("wrong length")
        return [_decode_value(v) for v in values]
    except InvalidCursor:
        raise
    except Exception as exc:
        raise InvalidCursor("undecodable") from exc


def _after(field, direction, value):
    """Documents whose `field` comes strictly after `value` in this direction (nulls first when ascending)."""
    if direction == 1:
        return {field: {"$ne": None}} if value is None else {field: {"$gt": value}}
    return None if value is None else {"$or": [{field: {"$lt": value}}, {field: None}]}


def keyset_query(sort, values):
    branches = []
    for i, (field, direction) in enumerate(sort):
        after = _after(field, direction, values[i])
        if after is None:
            continue
        equal = {f: v for (f, _), v in zip(sort[:i], values[:i])}
        branches.append({**equal, **after} if not ("$or" in after and "$or" in equal) else {"$and": [equal, after]})
    return {"$or": branches} if branches else {"_id": {"$exists": False}}


def with_tiebreak(sort):
    sort = [tuple(s) for s in sort if s[0] != "_id"]
    return sort + [("_id", sort[-1][1] if sort else 1)]


def paginate(collection, query, sort, projection=None, limit=None, cursor=None, transform=None):
    """{"items", "next_cursor"} for this request (`limit`/`cursor` default to the query string).
    `transform` maps each raw document to its public form (after the cursor is taken from the raw one)."""
    sort = with_tiebreak(sort)
    cursor = request.args.get("cursor") if cursor is None else cursor
    limit = page_limit() if limit is None else limit
    if cursor:
        try:
            query = {"$and": [query, keyset_query(sort, decode_cursor(cursor, sort))]}
        except InvalidCursor:
            from util.http import error
            body, status = error(400, "Invalid cursor.", code="INVALID_CURSOR", fields=[{"field": "cursor", "rule": "format"}])
            abort(Response(body, status, content_type="application/json; charset=utf-8"))
    docs = list(collection.find(query, projection).sort(sort).limit(limit + 1))
    more = len(docs) > limit
    docs = docs[:limit]
    return {"items": [transform(d) for d in docs] if transform else docs,
            "next_cursor": encode_cursor(docs[-1], sort) if more and docs else None}


def everything(collection, query, sort, projection=None, transform=None):
    docs = list(collection.find(query, projection).sort(with_tiebreak(sort)))
    return {"items": [transform(d) for d in docs] if transform else docs, "next_cursor": None}
