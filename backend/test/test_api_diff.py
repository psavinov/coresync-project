"""Breaking-change check for the public spec (I-15.03)."""
import json

from scripts.api_diff import check, main

REMOVED = {"id": "response-required-property-removed", "level": 3, "operation": "PATCH",
           "path": "/api/v1/users/{user_id}/values/{value_id}", "text": "removed `color`"}
WARN = {"id": "request-property-removed", "level": 2, "operation": "POST", "path": "/api/v1/x", "text": "w"}


def test_unacknowledged_breaking_changes_fail_and_warnings_dont():
    errors, warnings = check([REMOVED, WARN], "# API changelog\n\n## Unreleased\n\n- Added things.\n")
    assert errors == [REMOVED] and warnings == [WARN]


def test_an_unreleased_entry_acknowledges_exactly_that_change():
    log = ("## Unreleased\n\n- BREAKING: response-required-property-removed PATCH "
           "/api/v1/users/{user_id}/values/{value_id} — colours moved to themes\n")
    assert check([REMOVED], log) == ([], [])
    other_path = log.replace("{value_id}", "{other}")
    assert check([REMOVED], other_path)[0] == [REMOVED]
    released = "## 2026-12-01\n\n" + log.replace("## Unreleased\n\n", "")       # old entries don't count
    assert check([REMOVED], released)[0] == [REMOVED]


def test_main_exit_codes(tmp_path):
    report, log = tmp_path / "b.json", tmp_path / "CHANGELOG.md"
    log.write_text("## Unreleased\n")
    report.write_text(json.dumps([REMOVED]))
    assert main(["x", str(report), str(log)]) == 1
    report.write_text("")                                   # oasdiff prints nothing when there are no changes
    assert main(["x", str(report), str(log)]) == 0


def test_the_spec_types_model_responses_without_secrets(app):
    from api_docs import build_spec
    spec = build_spec(app)
    op = spec["paths"]["/api/v1/users/{user_id}/values/{value_id}"]["patch"]
    assert op["responses"]["200"]["content"]["application/json"]["schema"] == {"$ref": "#/components/schemas/ValueResponse"}
    assert op["requestBody"]["content"]["application/json"]["schema"] == {"$ref": "#/components/schemas/ValueUpdate"}
    assert "color" in spec["components"]["schemas"]["ValueResponse"]["required"]
    login = spec["paths"]["/api/v1/auth/login"]["post"]
    assert "requestBody" not in login                        # credentials come as HTTP Basic, not a model
    user = spec["components"]["schemas"].get("UserResponse", {"properties": {}})
    assert "password" not in user["properties"] and "token_version" not in user["properties"]


def test_the_committed_snapshot_is_a_spec_of_this_api():
    import pathlib
    snapshot = json.loads((pathlib.Path(__file__).parents[2] / "backend/api-contract/openapi.snapshot.json").read_text())
    assert snapshot["openapi"].startswith("3.1") and "/api/v1/users/{user_id}/values" in snapshot["paths"]
    assert not any(p.startswith(("/api/v1/admin", "/api/v1/dev")) for p in snapshot["paths"])
