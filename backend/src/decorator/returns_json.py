from functools import wraps
from flask import Response


def returns_json(f):
    """Wrap a handler returning a JSON string, or a `(json_string, status)` tuple.

    CORS headers are added by flask-cors from the configured allow-list (BE-20).
    """
    @wraps(f)
    def decorated(*args, **kwargs):
        result = f(*args, **kwargs)
        if isinstance(result, Response):   # a file download (I-05.10) whose errors are still JSON
            return result
        status = 200

        # BE-01: detect the status tuple by type, not by len(): a 2-char body
        # such as "[]" or "{}" must not be unpacked into (body, status).
        headers = None
        if isinstance(result, tuple):
            r, status, *rest = result   # optional third item: extra headers
            headers = rest[0] if rest else None
        else:
            r = result

        return Response(r, status, content_type="application/json; charset=utf-8", headers=headers)
    return decorated
