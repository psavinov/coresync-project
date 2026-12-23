import json

from flask import Flask

from conftest import auth, insert_user, make_token
from decorator.returns_json import returns_json
from decorator.token_required import token_required
from helpers import body


# ---------------------------------------------------------------- returns_json

def _call(app, fn):
    with app.test_request_context():
        return returns_json(fn)()


def test_returns_json_wraps_plain_string(app):
    resp = _call(app, lambda: json.dumps({"a": 1}))
    assert resp.status_code == 200
    assert resp.content_type == "application/json; charset=utf-8"
    assert json.loads(resp.get_data()) == {"a": 1}


def test_returns_json_honours_status_tuple(app):
    resp = _call(app, lambda: (json.dumps({"error": "x"}), 404))
    assert resp.status_code == 404
    assert json.loads(resp.get_data()) == {"error": "x"}


def test_returns_json_leaves_cors_to_flask_cors(app):
    resp = _call(app, lambda: "{\"k\": 1}")
    assert "Access-Control-Allow-Origin" not in resp.headers


def test_returns_json_empty_list_body(app):
    resp = _call(app, lambda: "[]")
    assert resp.status_code == 200
    assert resp.get_data(as_text=True) == "[]"


def test_returns_json_empty_object_body(app):
    resp = _call(app, lambda: "{}")
    assert resp.status_code == 200
    assert resp.get_data(as_text=True) == "{}"


# -------------------------------------------------------------- token_required

def _protected_app():
    app = Flask("token-test")
    import main
    app.config.update(main.app.config)

    @app.route("/users/<user_id>/thing")
    @returns_json
    @token_required
    def thing(user_id):
        return json.dumps({"ok": user_id})

    return app.test_client()


def test_token_missing_returns_401(db):
    resp = _protected_app().get("/users/u1/thing")
    assert resp.status_code == 401
    assert body(resp)["error"] == "Unauthorized"


def test_token_valid_passes_through(db):
    insert_user(db)
    resp = _protected_app().get("/users/u1/thing", headers=auth("u1"))
    assert resp.status_code == 200
    assert body(resp) == {"ok": "u1"}


def test_token_for_unknown_user_returns_401(db):
    resp = _protected_app().get("/users/ghost/thing", headers=auth("ghost"))
    assert resp.status_code == 401


def test_token_for_other_user_returns_403(db):
    insert_user(db)
    insert_user(db, user_id="u2", email="b@x.com")
    resp = _protected_app().get("/users/u2/thing", headers=auth("u1"))
    assert resp.status_code == 403
    assert body(resp)["error"] == "Forbidden"


def test_token_expired_returns_401(db):
    insert_user(db)
    resp = _protected_app().get("/users/u1/thing", headers=auth("u1", minutes=-1))
    assert resp.status_code == 401


def test_token_bad_signature_returns_401(db):
    insert_user(db)
    headers = {"Authorization": f"Bearer {make_token('u1', secret='not-the-secret-' * 3)}"}
    resp = _protected_app().get("/users/u1/thing", headers=headers)
    assert resp.status_code == 401


def test_token_header_without_scheme_returns_401(db):
    insert_user(db)
    resp = _protected_app().get("/users/u1/thing", headers={"Authorization": make_token("u1")})
    assert resp.status_code == 401


def test_token_errors_do_not_leak_exception_text(db):
    insert_user(db)
    resp = _protected_app().get("/users/u1/thing", headers=auth("u1", minutes=-1))
    assert "signature" not in body(resp)["error"].lower()
