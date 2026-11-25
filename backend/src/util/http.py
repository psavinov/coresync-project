"""Uniform JSON error responses and request-body helpers (BE-08, BE-12)."""
import json

from flask import abort, request

STATUS_NAMES = {
    400: "Bad Request", 401: "Unauthorized", 403: "Forbidden", 404: "Not Found",
    409: "Conflict", 429: "Too Many Requests", 500: "Internal Server Error",
    503: "Service Unavailable",
}

# Server-controlled fields a client must never set on create.
PROTECTED_CREATE_FIELDS = ("_id", "id", "user_id", "create_date", "last_modified_date")


def error(status, message, name=None):
    """`(json_body, status)` tuple for handlers wrapped with @returns_json."""
    return json.dumps({"message": message, "error": name or STATUS_NAMES.get(status, "Error")}), status


def not_found(entity):
    return error(404, f"{entity} not found.")


def json_body():
    """The request JSON object, or a 400 if the body is missing/not an object."""
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        abort(400, description="Request body must be a JSON object.")
    return body


def create_body(user_id):
    """JSON body for a create endpoint, with server-controlled fields replaced."""
    body = {k: v for k, v in json_body().items() if k not in PROTECTED_CREATE_FIELDS}
    body["user_id"] = user_id
    return body
