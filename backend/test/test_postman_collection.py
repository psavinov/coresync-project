"""The Postman collection in docs/api/postman/ (scripts/postman_collection.py)."""
import json

import pytest

from scripts import postman_collection as postman
from scripts.dump_openapi import build as dump


@pytest.fixture(scope="module")
def spec():
    return dump(include_staff=True)


def test_committed_files_are_current(spec):
    for name, text in postman.render(spec).items():
        assert (postman.OUT / name).read_text(encoding="utf-8") == text, f"{name} is stale: run `make api-postman`"


def test_every_operation_has_a_request_and_no_secret_is_filled_in(spec):
    collection, environment = postman.build(spec)
    requests = [r for folder in collection["item"] for r in folder["item"]]
    operations = sum(method in postman.METHODS for item in spec["paths"].values() for method in item)
    assert len(requests) == operations + len(postman.EXTRA)
    assert all(r["request"]["url"]["raw"].startswith(("{{baseUrl}}/", "{{eventsUrl}}/")) for r in requests)
    values = {v["key"]: v for v in environment["values"]}
    assert {"baseUrl", "token"} <= set(values)
    assert not any(values[name]["value"] for name in postman.SECRETS & set(values))


@pytest.mark.parametrize("change, message", [
    (lambda op: op.update(requestBody={"content": {}}), "No example body"),
    (lambda op: op.update(tags=["brand_new"]), "No folder"),
])
def test_a_route_without_an_example_or_folder_is_refused(spec, change, message):
    changed = json.loads(json.dumps(spec))
    change(changed["paths"]["/api/v1/version"]["get"])
    with pytest.raises(SystemExit, match=message):
        postman.build(changed)


def test_an_example_for_a_missing_route_is_refused(spec):
    paths = {path: item for path, item in spec["paths"].items() if not path.endswith("/survey")}
    with pytest.raises(SystemExit, match="survey"):
        postman.build({**spec, "paths": paths})


def test_main_writes_both_files(tmp_path, capsys):
    assert postman.main(["postman_collection", str(tmp_path)]) == 0
    assert {p.name for p in tmp_path.iterdir()} == {p.name for p in postman.OUT.glob("*.json")}
    assert postman.main(["postman_collection", "a", "b"]) == 2
