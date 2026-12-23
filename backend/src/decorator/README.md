# Endpoint decorators

| Decorator | What it does |
|-----------|--------------|
| `@returns_json` ([`returns_json.py`](returns_json.py)) | Turns the returned string or `(string, status)` into a JSON response |
| `@token_required` ([`token_required.py`](token_required.py)) | 401 without a valid token; 403 when the path belongs to another user |
| `@requires_recent_auth` ([`recent_auth.py`](recent_auth.py)) | Asks for a fresh login before a sensitive change |

Put `@returns_json` above `@token_required`, so that a refusal is JSON as well. Plan limits have their own decorators in
[`backend/src/rbac/decorators.py`](../rbac/decorators.py).
