"""OpenAPI 3.1 description of the API, generated from the code (I-15.02, plans/15 §15.1).

No framework: the spec is built from what the app already has, so it can't drift from it.

* **Paths and methods:** every `/api/v1` rule in the URL map (admin and dev routes only in the staff spec).
* **Summary / description:** the handler's docstring (decorators keep it through `functools.wraps`).
* **Security:** `@token_required` / `@admin_required` in the decorator chain → bearer token.
* **Request body:** the Pydantic models the handler builds (`Model(**body)`, `Model.model_validate(…)`) become
  component schemas via `model_json_schema()`; keys read straight from the body (`json_body().get("ids")`) are
  listed as properties of an inline schema.
* **Responses:** success statuses from `return …, 201`; errors from `error(<status>, …, code="CODE")`,
  `not_found(…)`, the shared decorators (401 / 403 / 429 with their codes) and the global handlers (400
  `VALIDATION_ERROR`). Every error uses the `Error` schema `{code, message, error, fields?}`; the possible `code`
  values are listed per status (`docs/api/error-codes.md`). List endpoints using `util.pagination` get the
  `{items, next_cursor}` envelope.

`api_doc(...)` on a handler overrides or adds anything (e.g. a response model) where inference isn't enough.
"""
import ast
import inspect
import re
import textwrap

from pydantic import BaseModel

from util.api_version import PREFIX
from util.http import STATUS_NAMES, default_code
from util.idempotency import HEADER as IDEMPOTENCY_HEADER, is_idempotent

OPENAPI_VERSION = "3.1.0"
BODY_METHODS = {"POST", "PUT", "PATCH"}
STAFF_PREFIXES = (PREFIX + "/admin/", PREFIX + "/dev/")
SKIP_RULES = {PREFIX + "/openapi.json", PREFIX + "/docs"}
BODY_READERS = {"json_body", "create_body", "get_json"}
PAGINATION_HELPERS = {"paginate", "everything"}
REF = "#/components/schemas/{model}"

# What the shared decorators and helpers can answer, beyond the handler's own code.
DECORATOR_ERRORS = {
    "token_required": {401: {"UNAUTHORIZED"}, 403: {"FORBIDDEN"}},
    "admin_required": {401: {"UNAUTHORIZED", "MFA_REQUIRED", "REAUTH_REQUIRED"}, 403: {"FORBIDDEN"},
                       429: {"RATE_LIMITED"}},
    "requires_feature": {403: {"FEATURE_NOT_AVAILABLE"}},
    "uses_quota": {403: {"LIMIT_REACHED"}},
    "requires_recent_auth": {401: {"UNAUTHORIZED", "REAUTH_REQUIRED", "REAUTH_FAILED", "MFA_REQUIRED"},
                             403: {"FORBIDDEN"}, 429: {"RATE_LIMITED"}},
    "rate_limit": {429: {"RATE_LIMITED"}},
}
CALL_ERRORS = {
    "not_found": {404: {"NOT_FOUND"}},
    "check_limit": {403: {"LIMIT_REACHED"}},
    "require_enabled": {403: {"FEATURE_NOT_AVAILABLE"}},
    "recent_auth_error": {401: {"REAUTH_REQUIRED"}},
    "json_body": {400: {"BAD_REQUEST"}},
    "guarded_update": {404: {"NOT_FOUND"}, 412: {"PRECONDITION_FAILED"}},
    "create_body": {400: {"BAD_REQUEST"}},
}
IDEMPOTENCY_PARAM = {
    "name": IDEMPOTENCY_HEADER, "in": "header", "required": False, "schema": {"type": "string", "maxLength": 255},
    "description": "Unique per create; resend the same key on retry to get the original response back "
                   "(`Idempotent-Replayed: true`), kept 24 h (I-15.05, docs/api/idempotency.md).",
}
IF_MATCH_PARAM = {
    "name": "If-Match", "in": "header", "required": False, "schema": {"type": "string", "examples": ['"3"']},
    "description": "The item's ETag (`\"<version>\"`) as loaded; a newer version answers 412 PRECONDITION_FAILED "
                   "and writes nothing (I-15.06, docs/api/concurrency.md).",
}
IDEMPOTENCY_ERRORS = {400: {"IDEMPOTENCY_KEY_INVALID"}, 409: {"IDEMPOTENCY_IN_PROGRESS"},
                      422: {"IDEMPOTENCY_KEY_REUSED"}}
AUTH_DECORATORS = {"token_required", "admin_required", "requires_recent_auth"}

ERROR_SCHEMA = {
    "type": "object",
    "required": ["code", "message"],
    "properties": {
        "code": {"type": "string", "description": "Stable error code (docs/api/error-codes.md); clients translate it."},
        "message": {"type": "string", "description": "English message for logs and API clients."},
        "error": {"type": "string", "description": "HTTP status name."},
        "fields": {"type": "array", "description": "Per-field validation problems (400 VALIDATION_ERROR).",
                   "items": {"type": "object", "properties": {"field": {"type": "string"},
                                                              "rule": {"type": "string"},
                                                              "params": {"type": "object"}}}},
        "params": {"type": "object", "description": "Values for the translated message."},
    },
    "additionalProperties": True,
}
PAGE_SCHEMA = {
    "type": "object",
    "required": ["items"],
    "properties": {"items": {"type": "array", "items": {"type": "object"}},
                   "next_cursor": {"type": ["string", "null"],
                                   "description": "Pass as `cursor` for the next page; null on the last page."}},
}
PAGE_PARAMS = [
    {"name": "limit", "in": "query", "required": False, "schema": {"type": "integer", "minimum": 1}},
    {"name": "cursor", "in": "query", "required": False, "schema": {"type": "string"}},
]


def api_doc(**overrides):
    """Attach explicit OpenAPI details to a handler (merged over what's inferred): `request=Model`,
    `response=Model` (or `{status: Model}`), `summary`, `description`, `errors={status: {"CODE", …}}`,
    `success=201`, `tags=[…]`, `security=[{"basicAuth": []}]`. Put it directly above the function, below `@bp.route` and the other decorators."""
    def mark(fn):
        fn._api_doc = {**getattr(fn, "_api_doc", {}), **overrides}
        return fn
    return mark


def _chain(view):
    """(decorator names applied, innermost function)."""
    names, fn = [], view
    while hasattr(fn, "__wrapped__"):
        # `wraps` copies the handler's __qualname__ onto the wrapper; the code object keeps the real one
        # ("token_required.<locals>.decorated").
        code = getattr(fn, "__code__", None)
        qualname = getattr(code, "co_qualname", None) or fn.__qualname__
        outer = qualname.split(".<locals>")[0].split(".")[-1]
        names.append(outer)
        fn = fn.__wrapped__
    return names, fn


def _source_tree(fn):
    try:
        return ast.parse(textwrap.dedent(inspect.getsource(fn)))
    except (OSError, TypeError, SyntaxError):
        return None


def _call_name(node):
    func = node.func
    if isinstance(func, ast.Name):
        return func.id
    if isinstance(func, ast.Attribute):
        return func.attr
    return None


def _model_from(node, env):
    """The Pydantic model a call constructs or validates with, if any."""
    func = node.func
    target = None
    if isinstance(func, ast.Name):
        target = env.get(func.id)
    elif isinstance(func, ast.Attribute) and func.attr in ("model_validate", "model_validate_json") \
            and isinstance(func.value, ast.Name):
        target = env.get(func.value.id)
    return target if inspect.isclass(target) and issubclass(target, BaseModel) and target is not BaseModel else None


class _Facts(ast.NodeVisitor):
    """What a handler's source says about its request and responses."""

    def __init__(self, env):
        self.env = env
        self.models, self.body_keys, self.calls = [], [], set()
        self.statuses, self.errors = set(), {}
        self.reads_body = False
        self.body_names = set()
        # I-15.03: `return Model(...).to_json()` / `return name.to_json()` → the response model (by status).
        self.responses = {}
        self.model_names = {}           # local name → model it was built from
        self._response_calls = set()
        self.body_models = []           # models built from the request body (the request schema when known)

    def _add_error(self, status, code):
        self.errors.setdefault(status, set()).add(code or default_code(status))

    def visit_Assign(self, node):
        if isinstance(node.value, ast.Call) and _call_name(node.value) in BODY_READERS:
            self.body_names |= {t.id for t in node.targets if isinstance(t, ast.Name)}
        if isinstance(node.value, ast.Call):
            model = _model_from(node.value, self.env)
            if model:
                self.model_names.update({t.id: model for t in node.targets if isinstance(t, ast.Name)})
        self.generic_visit(node)

    def visit_Call(self, node):
        name = _call_name(node)
        if name:
            self.calls.add(name)
        if name in BODY_READERS:
            self.reads_body = True
        model = None if id(node) in self._response_calls else _model_from(node, self.env)
        if model and model not in self.models:
            self.models.append(model)
        if model and self._uses_body(node) and model not in self.body_models:
            self.body_models.append(model)
        # body.get("key") / json_body().get("key")
        if isinstance(node.func, ast.Attribute) and node.func.attr == "get" and node.args \
                and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
            owner = node.func.value
            if (isinstance(owner, ast.Call) and _call_name(owner) in BODY_READERS) or \
                    (isinstance(owner, ast.Name) and owner.id in self.body_names):
                self._key(node.args[0].value)
        if name == "error" and node.args and isinstance(node.args[0], ast.Constant) \
                and isinstance(node.args[0].value, int):
            code = next((k.value.value for k in node.keywords
                         if k.arg == "code" and isinstance(k.value, ast.Constant)), None)
            self._add_error(node.args[0].value, code)
        self.generic_visit(node)

    def visit_Subscript(self, node):          # body["key"]
        if isinstance(node.value, ast.Name) and node.value.id in self.body_names \
                and isinstance(node.slice, ast.Constant) and isinstance(node.slice.value, str):
            self._key(node.slice.value)
        self.generic_visit(node)

    def visit_Return(self, node):
        value = node.value
        status = None
        if isinstance(value, ast.Tuple) and len(value.elts) >= 2 and isinstance(value.elts[1], ast.Constant) \
                and isinstance(value.elts[1].value, int) and value.elts[1].value < 400:
            status = value.elts[1].value
            self.statuses.add(status)
        body = value.elts[0] if isinstance(value, ast.Tuple) and value.elts else value
        if isinstance(body, ast.Call) and isinstance(body.func, ast.Attribute) and body.func.attr == "to_json":
            owner = body.func.value
            model = None
            if isinstance(owner, ast.Call):
                model = _model_from(owner, self.env)
                if model:
                    self._response_calls.add(id(owner))    # built only to answer: not a request model
            elif isinstance(owner, ast.Name):
                model = self.model_names.get(owner.id)
            if model:
                self.responses.setdefault(status, [])
                if model not in self.responses[status]:
                    self.responses[status].append(model)
        self.generic_visit(node)

    def _uses_body(self, node):
        for arg in [*node.args, *(k.value for k in node.keywords)]:
            for sub in ast.walk(arg):
                if (isinstance(sub, ast.Name) and sub.id in self.body_names) or \
                        (isinstance(sub, ast.Call) and _call_name(sub) in BODY_READERS):
                    return True
        return False

    def _key(self, key):
        if key not in self.body_keys:
            self.body_keys.append(key)


def _path(rule):
    """Werkzeug `<int:id>` → OpenAPI `{id}`, plus the parameter list."""
    params = []

    def repl(match):
        converter, name = match.group(1), match.group(2)
        schema = {"type": "integer"} if converter == "int" else {"type": "number"} if converter == "float" \
            else {"type": "string"}
        params.append({"name": name, "in": "path", "required": True, "schema": schema})
        return "{" + name + "}"

    return re.sub(r"<(?:(\w+)(?:\([^)]*\))?:)?(\w+)>", repl, rule.rule), params


def _summary(fn, endpoint):
    doc = inspect.getdoc(fn) or ""
    first, _, rest = doc.partition("\n\n")
    summary = " ".join(first.split()) or endpoint.split(".")[-1].replace("_", " ").capitalize()
    return summary[:200], rest.strip() or None


class _Builder:
    def __init__(self, app, include_staff):
        self.app = app
        self.include_staff = include_staff
        self.schemas = {"Error": ERROR_SCHEMA, "Page": PAGE_SCHEMA}

    def model_ref(self, model):
        name = model.__name__
        if name not in self.schemas:
            schema = model.model_json_schema(ref_template=REF)
            for def_name, definition in schema.pop("$defs", {}).items():
                self.schemas.setdefault(def_name, definition)
            self.schemas[name] = schema
        return {"$ref": REF.format(model=name)}

    def response_ref(self, model):
        """What `model.to_json()` sends: serialization schema without `JSON_EXCLUDE` fields (passwords...)."""
        excluded = set(getattr(model, "JSON_EXCLUDE", set()) or set())
        name = model.__name__ + "Response"
        if name not in self.schemas:
            schema = model.model_json_schema(ref_template=REF, mode="serialization", by_alias=True)
            for def_name, definition in schema.pop("$defs", {}).items():
                self.schemas.setdefault(def_name, definition)
            for field in excluded:
                schema.get("properties", {}).pop(field, None)
            # `to_json()` dumps every field (nulls included), so each one is always present in the response.
            schema["required"] = sorted(schema.get("properties", {}))
            schema["title"] = name
            self.schemas[name] = schema
        return {"$ref": REF.format(model=name)}

    def operation(self, rule, method, view):
        decorators, fn = _chain(view)
        overrides = getattr(fn, "_api_doc", {})
        facts = _Facts({**getattr(fn, "__globals__", {})})
        self.visit_with_helpers(fn, facts)
        summary, description = _summary(fn, rule.endpoint)
        op = {"operationId": f"{rule.endpoint.replace('.', '_')}_{method.lower()}",
              "summary": overrides.get("summary", summary),
              "tags": overrides.get("tags", [rule.endpoint.split(".")[0]])}
        if overrides.get("description", description):
            op["description"] = overrides.get("description", description)
        if "security" in overrides:
            op["security"] = overrides["security"]
        elif AUTH_DECORATORS & set(decorators):
            op["security"] = [{"bearerAuth": []}]

        # Request body
        if method in BODY_METHODS and (facts.reads_body or "request" in overrides):
            schema = self.request_schema(overrides.get("request"), facts)
            op["requestBody"] = {"required": True, "content": {"application/json": {"schema": schema}}}

        # Responses
        paginated = bool(PAGINATION_HELPERS & facts.calls)
        if paginated and method == "GET":
            op["parameters"] = list(PAGE_PARAMS)
        responses = {}
        success = overrides.get("success") or (min(facts.statuses) if facts.statuses else 200)
        response_models = overrides.get("response")
        if response_models is not None and not isinstance(response_models, dict):
            response_models = {success: response_models}
        for status in sorted(facts.statuses | {success} | set(response_models or {})):
            model = (response_models or {}).get(status)
            inferred = facts.responses.get(status) or (facts.responses.get(None) if status == success else None)
            if model is not None:
                schema = self.model_ref(model) if inspect.isclass(model) else model
            elif inferred:
                refs = [self.response_ref(m) for m in inferred]
                schema = refs[0] if len(refs) == 1 else {"oneOf": refs}
            elif paginated and status == success:
                schema = {"oneOf": [{"$ref": REF.format(model="Page")}, {"type": "array", "items": {"type": "object"}}]}
            else:
                schema = {"type": ["object", "array"]}
            responses[str(status)] = {"description": "Success", "content": {"application/json": {"schema": schema}}}
        errors = {status: set(codes) for status, codes in facts.errors.items()}
        for name in decorators:
            for status, codes in DECORATOR_ERRORS.get(name, {}).items():
                errors.setdefault(status, set()).update(codes)
        for name in facts.calls:
            for status, codes in CALL_ERRORS.get(name, {}).items():
                errors.setdefault(status, set()).update(codes)
        if (facts.reads_body and facts.models) or "request" in overrides:
            errors.setdefault(400, set()).add("VALIDATION_ERROR")
        if is_idempotent(view):
            for status, codes in IDEMPOTENCY_ERRORS.items():
                errors.setdefault(status, set()).update(codes)
        for status, codes in (overrides.get("errors") or {}).items():
            errors.setdefault(int(status), set()).update(codes)
        errors.setdefault(500, set()).add("SERVER_ERROR")
        for status in sorted(errors):
            codes = sorted(errors[status])
            responses[str(status)] = {
                "description": f"{STATUS_NAMES.get(status, 'Error')}: " + ", ".join(f"`{c}`" for c in codes),
                "content": {"application/json": {"schema": {
                    "allOf": [{"$ref": REF.format(model="Error")},
                              {"properties": {"code": {"enum": codes}}}]}}},
            }
        op["responses"] = responses
        if is_idempotent(view):
            op.setdefault("parameters", []).append(IDEMPOTENCY_PARAM)
        if "guarded_update" in facts.calls:
            op.setdefault("parameters", []).append(IF_MATCH_PARAM)
        op["x-error-codes"] = {str(s): sorted(c) for s, c in sorted(errors.items())}
        return op

    @staticmethod
    def visit_with_helpers(fn, facts, depth=2, seen=None):
        """The handler's source, then (up to `depth` levels) the same-module helpers it calls: a helper that builds
        the model or returns an error is part of the endpoint's contract."""
        seen = seen if seen is not None else set()
        if fn in seen:
            return
        seen.add(fn)
        tree = _source_tree(fn)
        if tree is None:
            return
        before = set(facts.calls)
        facts.visit(tree)
        if depth <= 0:
            return
        env = getattr(fn, "__globals__", {})
        for name in sorted(facts.calls - before):
            helper = env.get(name)
            if inspect.isfunction(helper) and helper.__module__ == fn.__module__ and not hasattr(helper, "__wrapped__"):
                _Builder.visit_with_helpers(helper, facts, depth - 1, seen)

    def create_ref(self, model):
        """A create body: the model without the fields the server sets (`util.http.PROTECTED_CREATE_FIELDS`)."""
        from util.http import PROTECTED_CREATE_FIELDS
        name = model.__name__ + "Create"
        if name not in self.schemas:
            schema = model.model_json_schema(ref_template=REF, by_alias=True)
            for def_name, definition in schema.pop("$defs", {}).items():
                self.schemas.setdefault(def_name, definition)
            for field in PROTECTED_CREATE_FIELDS:
                schema.get("properties", {}).pop(field, None)
            schema["required"] = [f for f in schema.get("required", []) if f not in PROTECTED_CREATE_FIELDS]
            schema["title"] = name
            self.schemas[name] = schema
        return {"$ref": REF.format(model=name)}

    def request_schema(self, explicit, facts):
        if explicit is not None:
            return self.model_ref(explicit) if inspect.isclass(explicit) else explicit
        models = facts.body_models or facts.models
        if models:
            make = self.create_ref if "create_body" in facts.calls else self.model_ref
            refs = [make(m) for m in models]
            return refs[0] if len(refs) == 1 else {"oneOf": refs}
        schema = {"type": "object", "additionalProperties": True}
        if facts.body_keys:
            schema["properties"] = {key: {} for key in facts.body_keys}
        return schema

    def build(self):
        paths = {}
        for rule in sorted(self.app.url_map.iter_rules(), key=lambda r: r.rule):
            if not rule.rule.startswith(PREFIX + "/") or rule.rule in SKIP_RULES or rule.endpoint == "static":
                continue
            if not self.include_staff and rule.rule.startswith(STAFF_PREFIXES):
                continue
            view = self.app.view_functions.get(rule.endpoint)
            if view is None:
                continue
            path, params = _path(rule)
            item = paths.setdefault(path, {})
            for method in sorted((rule.methods or set()) - {"HEAD", "OPTIONS"}):
                op = self.operation(rule, method, view)
                if params:
                    op["parameters"] = params + op.get("parameters", [])
                item[method.lower()] = op
        return {
            "openapi": OPENAPI_VERSION,
            "info": {
                "title": "CoreSync API",
                "version": "1",
                "description": "Generated from the code (I-15.02). Errors are `{code, message}`; codes are listed per "
                               "response. Old unversioned paths are deprecated aliases (docs/api/versioning.md).",
            },
            "servers": [{"url": "/"}],
            "paths": paths,
            "components": {
                "schemas": dict(sorted(self.schemas.items())),
                "securitySchemes": {
                    "bearerAuth": {"type": "http", "scheme": "bearer", "bearerFormat": "JWT"},
                    "basicAuth": {"type": "http", "scheme": "basic", "description": "Email and password (login only)."},
                    "refreshCookie": {"type": "apiKey", "in": "cookie", "name": "__Secure-cs_refresh",
                                      "description": "httpOnly refresh cookie (web)."},
                },
            },
        }


def build_spec(app, include_staff=False):
    """The OpenAPI document as a dict. Public by default; `include_staff` adds `/admin/*` and dev routes."""
    return _Builder(app, include_staff).build()
