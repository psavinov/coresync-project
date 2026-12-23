"""Uniform JSON error responses and request-body helpers (BE-08, BE-12)."""
import json

from flask import abort, request

from util.json_util import custom_json_util

STATUS_NAMES = {
    400: "Bad Request", 401: "Unauthorized", 403: "Forbidden", 404: "Not Found", 405: "Method Not Allowed",
    409: "Conflict", 413: "Payload Too Large", 415: "Unsupported Media Type", 429: "Too Many Requests",
    500: "Internal Server Error", 503: "Service Unavailable",
}

# I-01.10: every error body has a stable `code` the frontend translates (`errors.<CODE>`), falling back to
# `message` (English, for logs and API clients). Specific codes are passed by the call site; otherwise the
# status decides. Keep docs/api/error-codes.md in sync.
STATUS_CODES = {
    400: "BAD_REQUEST", 401: "UNAUTHORIZED", 403: "FORBIDDEN", 404: "NOT_FOUND", 405: "METHOD_NOT_ALLOWED",
    409: "CONFLICT", 413: "PAYLOAD_TOO_LARGE", 415: "UNSUPPORTED_MEDIA_TYPE", 429: "RATE_LIMITED",
    500: "SERVER_ERROR", 503: "SERVICE_UNAVAILABLE",
}


def default_code(status):
    return STATUS_CODES.get(status) or ("SERVER_ERROR" if status >= 500 else "BAD_REQUEST")

# Server-controlled fields a client must never set on create.
PROTECTED_CREATE_FIELDS = ("_id", "id", "user_id", "create_date", "last_modified_date", "version", "pauses", "paused")


def error(status, message, name=None, code=None, **extra):
    """`(json_body, status)` tuple for handlers wrapped with @returns_json: `{code, message, error, ...extra}`."""
    body = {"code": code or default_code(status), "message": message, "error": name or STATUS_NAMES.get(status, "Error")}
    body.update(extra)
    return json.dumps(body), status


def dumps(payload, status=200):
    """`(json_body, status)` success tuple for @returns_json handlers; ObjectId/datetime via `custom_json_util`."""
    return json.dumps(payload, default=custom_json_util), status


def not_found(entity):
    return error(404, f"{entity} not found.", code="NOT_FOUND", params={"entity": entity.lower()})


def json_body():
    """The request JSON object, or a 400 if the body is missing/not an object."""
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        abort(400, description="Request body must be a JSON object.")
    return body


MAX_ID_LENGTH = 64


def body_id(body, key, required=True):
    """B-027: `(id, None)` when `body[key]` is a plain string id (or absent and not required), else `(None, 400)`.

    Run before an id from a JSON body reaches a Mongo filter, so an object such as `{"$ne": null}` can never act
    as a query operator (ASVS V1.2.4)."""
    value = body.get(key)
    if value is None and not required:
        return None, None
    if not isinstance(value, str) or not 0 < len(value) <= MAX_ID_LENGTH or value.startswith("$"):
        return None, error(400, f"`{key}` must be an id.", code="VALIDATION_ERROR",
                           fields=[{"field": key, "rule": "required" if value is None else "format", "params": {}}])
    return value, None


def create_body(user_id):
    """JSON body for a create endpoint, with server-controlled fields replaced."""
    body = {k: v for k, v in json_body().items() if k not in PROTECTED_CREATE_FIELDS}
    body["user_id"] = user_id
    return body


# Pydantic error type → (rule, params from ctx). Number bounds become `range` with both ends when the field's
# bounds are known (validation_fields), so the FE can say "Importance must be between 1 and 5".
_RULES = {
    "missing": ("required", {}),
    "string_too_short": ("min_length", {"min_length": "min"}),
    "string_too_long": ("max_length", {"max_length": "max"}),
    "string_pattern_mismatch": ("format", {}),
    "greater_than_equal": ("range", {"ge": "min"}),
    "less_than_equal": ("range", {"le": "max"}),
    "greater_than": ("range", {"gt": "min"}),
    "less_than": ("range", {"lt": "max"}),
    "literal_error": ("one_of", {"expected": "allowed"}),
    "enum": ("one_of", {"expected": "allowed"}),
}


def _field_bounds():
    from db.model.types import Weight
    bounds = {}
    for item in Weight.__metadata__[0].metadata:   # annotated_types Ge / Le
        if hasattr(item, "ge"):
            bounds["min"] = item.ge
        if hasattr(item, "le"):
            bounds["max"] = item.le
    return {"weight": bounds}


def validation_fields(exc):
    """`[{field, rule, params}]` for a pydantic ValidationError (I-01.10)."""
    bounds = _field_bounds()
    fields = []
    for e in exc.errors():
        field = ".".join(str(p) for p in e["loc"]) or "body"
        rule, ctx_map = _RULES.get(e["type"], (e["type"], {}))
        ctx = e.get("ctx") or {}
        params = {name: ctx[key] for key, name in ctx_map.items() if key in ctx}
        if rule == "range" and field.split(".")[-1] in bounds:
            params = dict(bounds[field.split(".")[-1]])
        fields.append({"field": field, "rule": rule, "params": {k: v if isinstance(v, (int, float, str, bool, type(None))) else str(v) for k, v in params.items()}})
    return fields
