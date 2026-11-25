"""In-house bot protection: honeypot, ALTCHA proof of work, fill time, replay (plans/11 I-13.08)."""
import base64
import json

import altcha
import pytest

from conftest import APP
from helpers import body
from util import bot_protection
from util.bot_protection import FAILURE_MESSAGE, verify_human


def solve(challenge):
    solution = altcha.solve_challenge_v1(challenge["challenge"], challenge["salt"], challenge["algorithm"],
                                         challenge["maxnumber"], 0)
    return base64.b64encode(json.dumps({
        "algorithm": challenge["algorithm"], "challenge": challenge["challenge"], "number": solution.number,
        "salt": challenge["salt"], "signature": challenge["signature"],
    }).encode()).decode()


@pytest.fixture
def clock(monkeypatch):
    now = [1_800_000_000.0]
    monkeypatch.setattr(bot_protection, "_now", lambda: now[0])
    return now


@pytest.fixture
def easy(monkeypatch):
    monkeypatch.setitem(APP.config, "altcha_max_number", 2000)


def fresh_payload(client, clock):
    challenge = body(client.get("/auth/challenge"))
    clock[0] += 5                                   # a human takes a few seconds
    return solve(challenge)


def test_challenge_endpoint_shape(client, easy):
    data = body(client.get("/auth/challenge"))
    assert data["algorithm"] == "SHA-256"
    assert data["maxnumber"] == 2000
    assert "expires=" in data["salt"] and "issued=" in data["salt"]
    assert len(data["signature"]) == 64


def test_valid_solution_passes_once(client, db, clock, easy):
    payload = fresh_payload(client, clock)
    with APP.app_context():
        assert verify_human({"altcha": payload}) is None
        assert verify_human({"altcha": payload}) == "replayed"


@pytest.mark.parametrize("fields, reason", [
    ({"website": "http://spam.example"}, "honeypot"),
    ({}, "missing"),
    ({"altcha": ""}, "missing"),
    ({"altcha": 123}, "missing"),
    ({"altcha": "not-base64!!"}, "malformed"),
    ({"altcha": base64.b64encode(b"[1]").decode()}, "malformed"),
])
def test_rejections_without_solving(app, db, fields, reason):
    with app.app_context():
        assert verify_human(fields) == reason


def test_tampered_solution_is_invalid(client, db, clock, easy):
    data = json.loads(base64.b64decode(fresh_payload(client, clock)))
    data["number"] += 1
    with APP.app_context():
        assert verify_human({"altcha": base64.b64encode(json.dumps(data).encode()).decode()}) == "invalid"


def test_too_fast_submission(client, db, clock, easy):
    challenge = body(client.get("/auth/challenge"))
    clock[0] += 1
    with APP.app_context():
        assert verify_human({"altcha": solve(challenge)}) == "too_fast"


def test_challenge_signed_with_another_key_is_invalid(client, db, clock, easy, monkeypatch):
    payload = fresh_payload(client, clock)
    monkeypatch.setitem(APP.config, "secret_key", "another-secret-key-that-is-long-enough-xx")
    with APP.app_context():
        assert verify_human({"altcha": payload}) == "invalid"


def test_signup_end_to_end_with_altcha(client, db, clock, easy):
    from test_users import SIGNUP
    signup = {k: v for k, v in SIGNUP.items() if k != "altcha"}
    resp = client.post("/users", json={**signup, "altcha": fresh_payload(client, clock)})
    assert resp.status_code == 200, body(resp)
    assert client.post("/users", json={**signup, "email": "bot@example.com"}).status_code == 400
    resp = client.post("/users", json={**signup, "email": "bot2@example.com", "website": "x",
                                       "altcha": fresh_payload(client, clock)})
    assert resp.status_code == 400 and body(resp)["message"] == FAILURE_MESSAGE


def test_used_signatures_expire_via_ttl_index(db):
    info = db.altcha_used.index_information()["ttl_altcha_used"]
    assert info["expireAfterSeconds"] == 0
