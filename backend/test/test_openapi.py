"""OpenAPI spec generated from the code (I-15.02)."""
import json

import pytest

from api_docs import build_spec
from api_docs.controller import CACHE_KEY, REDOC_SRI
from app_factory import create_app
from util.api_version import PREFIX

METHODS = {"get", "post", "put", "patch", "delete"}


@pytest.fixture(scope="module")
def staff_spec():
    return build_spec(create_app({"TESTING": True}), include_staff=True)


def operations(spec):
    return [(path, method, op) for path, item in spec["paths"].items() for method, op in item.items()]


def resolve(spec, ref):
    node = spec
    for part in ref.lstrip("#/").split("/"):
        node = node[part]
    return node


def refs(node):
    if isinstance(node, dict):
        if "$ref" in node:
            yield node["$ref"]
        for value in node.values():
            yield from refs(value)
    elif isinstance(node, list):
        for value in node:
            yield from refs(value)


def test_every_v1_route_and_method_is_documented(staff_spec):
    app = create_app({"TESTING": True})
    documented = {(path, method) for path, method, _ in operations(staff_spec)}
    import re
    for rule in app.url_map.iter_rules():
        if not rule.rule.startswith(PREFIX + "/") or rule.rule in (PREFIX + "/openapi.json", PREFIX + "/docs"):
            continue
        path = re.sub(r"<(?:\w+(?:\([^)]*\))?:)?(\w+)>", r"{\1}", rule.rule)
        for method in (rule.methods or set()) - {"HEAD", "OPTIONS"}:
            assert (path, method.lower()) in documented, f"{method} {path} missing from the spec"
    assert len(documented) > 150


def test_document_shape_and_every_ref_resolves(staff_spec):
    assert staff_spec["openapi"] == "3.1.0"
    assert set(staff_spec["components"]["securitySchemes"]) >= {"bearerAuth", "basicAuth"}
    json.dumps(staff_spec)                                           # serialisable
    for ref in set(refs(staff_spec)):
        assert resolve(staff_spec, ref), ref
    ids = [op["operationId"] for _, _, op in operations(staff_spec)]
    assert len(ids) == len(set(ids))


def test_every_operation_has_a_summary_responses_and_error_codes(staff_spec):
    for path, method, op in operations(staff_spec):
        assert op["summary"], (method, path)
        statuses = {int(s) for s in op["responses"]}
        assert any(s < 400 for s in statuses), (method, path)
        errors = [s for s in statuses if s >= 400]
        assert errors, (method, path)
        for status in errors:
            schema = op["responses"][str(status)]["content"]["application/json"]["schema"]
            assert schema["allOf"][0] == {"$ref": "#/components/schemas/Error"}
            assert schema["allOf"][1]["properties"]["code"]["enum"], (method, path, status)


def test_request_bodies_come_from_the_pydantic_models(staff_spec):
    create_value = staff_spec["paths"][f"{PREFIX}/users/{{user_id}}/values"]["post"]
    schema = create_value["requestBody"]["content"]["application/json"]["schema"]
    assert schema == {"$ref": "#/components/schemas/ValueCreate"}
    value = staff_spec["components"]["schemas"]["ValueCreate"]
    assert "title" in value["properties"]
    assert "user_id" not in value["properties"] and "user_id" not in value["required"]   # set by the server (I-15.07)
    assert "VALIDATION_ERROR" in create_value["x-error-codes"]["400"]
    assert "LIMIT_REACHED" in create_value["x-error-codes"]["403"]          # check_limit("values.max")
    # Through a same-module helper: create_action → _prepare_action builds the Action model.
    create_action = staff_spec["paths"][f"{PREFIX}/users/{{user_id}}/actions"]["post"]
    assert create_action["requestBody"]["content"]["application/json"]["schema"] == {"$ref": "#/components/schemas/ActionCreate"}


def test_raw_body_keys_status_codes_and_handler_error_codes(staff_spec):
    reorder = staff_spec["paths"][f"{PREFIX}/users/{{user_id}}/values/order"]["put"]
    assert "ids" in reorder["requestBody"]["content"]["application/json"]["schema"]["properties"]
    assert reorder["x-error-codes"]["409"] == ["STALE_ORDER"]
    assert reorder["x-error-codes"]["400"] == ["BAD_REQUEST", "VALIDATION_ERROR"]
    assert reorder["security"] == [{"bearerAuth": []}]
    assert set(reorder["x-error-codes"]["401"]) >= {"UNAUTHORIZED"}


def test_explicit_annotations_and_public_endpoints(staff_spec):
    login = staff_spec["paths"][f"{PREFIX}/auth/login"]["post"]
    assert login["security"] == [{"basicAuth": []}]
    assert "RATE_LIMITED" in login["x-error-codes"]["429"]
    refresh = staff_spec["paths"][f"{PREFIX}/auth/refresh"]["post"]
    assert refresh["security"] == [{"refreshCookie": []}]
    mfa_setup = staff_spec["paths"][f"{PREFIX}/users/{{user_id}}/mfa/setup"]["post"]
    assert mfa_setup["security"] == [{"bearerAuth": []}]                 # @requires_recent_auth authenticates too
    assert "REAUTH_REQUIRED" in mfa_setup["x-error-codes"]["401"]
    csp = staff_spec["paths"][f"{PREFIX}/csp-reports"]["post"]
    assert "204" in csp["responses"] and "requestBody" in csp
    assert "security" not in staff_spec["paths"][f"{PREFIX}/auth/challenge"]["get"]   # public


def test_paginated_lists_document_the_envelope(staff_spec):
    values = staff_spec["paths"][f"{PREFIX}/users/{{user_id}}/values"]["get"]
    assert {p["name"] for p in values["parameters"]} >= {"user_id", "limit", "cursor"}
    assert "Page" in json.dumps(values["responses"]["200"])


def test_public_spec_hides_staff_routes(client):
    resp = client.get(f"{PREFIX}/openapi.json")
    assert resp.status_code == 200 and resp.content_type.startswith("application/json")
    spec = resp.get_json()
    assert not [p for p in spec["paths"] if p.startswith((f"{PREFIX}/admin/", f"{PREFIX}/dev/"))]
    assert f"{PREFIX}/users/{{user_id}}/values" in spec["paths"]


def test_staff_spec_and_docs_page_only_with_api_docs(db):
    off = create_app({"TESTING": True, "api_docs": False}).test_client()
    assert off.get(f"{PREFIX}/openapi.json?staff=1").status_code == 404
    assert off.get(f"{PREFIX}/docs").status_code == 404

    app = create_app({"TESTING": True, "api_docs": True})
    on = app.test_client()
    staff = on.get(f"{PREFIX}/openapi.json?staff=1").get_json()
    assert [p for p in staff["paths"] if p.startswith(f"{PREFIX}/admin/")]
    page = on.get(f"{PREFIX}/docs")
    assert page.status_code == 200 and page.content_type.startswith("text/html")
    assert REDOC_SRI in page.get_data(as_text=True)
    csp = page.headers["Content-Security-Policy"]
    assert "script-src https://cdn.redoc.ly" in csp and "frame-ancestors 'none'" in csp
    assert set(app.extensions[CACHE_KEY]) == {True}                  # built once, cached


def test_api_docs_defaults_to_dev_mode():
    from config import load_config
    assert load_config({"DEV_MODE": "true", "SECRET_KEY": "x" * 40})["api_docs"] is True
