"""SF-010: request size and JSON depth are limited in the app, not only by nginx."""
from app_factory import MAX_CONTENT_LENGTH


def test_deeply_nested_json_is_a_bad_request_not_a_server_error(client, db):
    depth = 100_000
    res = client.post("/api/v1/client-errors", data='{"a":' + "[" * depth + "]" * depth + "}",
                      content_type="application/json")
    assert res.status_code == 400
    assert db.error_events.count_documents({}) == 0


def test_normal_nesting_still_parses(client, db):
    res = client.post("/api/v1/client-errors", json={"type": "Error", "message": "x", "extra": [[[[{"a": 1}]]]]})
    assert res.status_code == 202


def test_bodies_over_the_app_cap_get_413(client):
    assert MAX_CONTENT_LENGTH >= 10 * 1024 * 1024     # the storage upload limit still fits
    res = client.post("/api/v1/client-errors", data=b"x" * (MAX_CONTENT_LENGTH + 1), content_type="application/json")
    assert res.status_code == 413
    assert res.get_json()["code"]
