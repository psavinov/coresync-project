"""Server-side analytics events (plans/11 I-14.04): one test per instrumented event."""
import json
from unittest import mock

import pytest

from controller import user_controller
from helpers import action_doc, body, goal_doc, value_doc
from test_auth import _fb, basic, fb_config  # noqa: F401  (fixture)
from test_email_verification import SIGNUP, token_from


@pytest.fixture(autouse=True)
def _salts():
    from analytics import tracking
    tracking._salt_cache.clear()


def events(db, name):
    docs = list(db.events.find({"name": name}))
    for doc in docs:   # never the raw user id
        assert "u1" not in json.dumps(doc, default=str).replace(doc["_id"], "")
    return docs


def test_user_signed_up_and_email_verified(client, db, outbox):
    with mock.patch.object(user_controller, "check_human", return_value=None):
        user_id = body(client.post("/users", json=SIGNUP))["_id"]
    [signed_up] = events(db, "user_signed_up")
    assert signed_up["props"] == {"method": "password"} and signed_up["locale"] == "es"
    assert user_id not in json.dumps(signed_up, default=str)
    client.post("/auth/verify-email", json={"token": token_from(outbox[0])})
    [verified] = events(db, "email_verified")
    assert verified["actor"] is None and signed_up["actor"] is None      # no analytics consent yet


def test_user_logged_in_password(client, db, user):
    client.post("/auth/login", headers=basic("user@example.com", "secret123"))
    client.post("/auth/login", headers=basic("user@example.com", "wrong"))      # failures aren't events
    assert [e["props"] for e in events(db, "user_logged_in")] == [{"method": "password"}]


def test_user_logged_in_google(client, db, user):
    with mock.patch("auth.auth_controller.id_token.verify_oauth2_token",
                    return_value={"email": "user@example.com", "email_verified": True}):
        client.post("/auth/google", json={"credential": "id-token"})
    assert [e["props"] for e in events(db, "user_logged_in")] == [{"method": "google"}]


@pytest.mark.usefixtures("fb_config")
def test_user_logged_in_facebook(client, db, user):
    with _fb():
        assert client.post("/auth/fb", json={"access_token": "fbtok"}).status_code == 200
    assert [e["props"] for e in events(db, "user_logged_in")] == [{"method": "facebook"}]


def test_value_created(client, db, headers):
    data = body(client.post("/users/u1/values", headers=headers,
                            json={"title": "Health", "custom": True, "weight": 3, "color": "#00ff00"}))
    [event] = events(db, "value_created")
    assert event["props"] == {"value_id": data["_id"], "from_template": False}


def test_goal_created_and_achieved_once(client, db, headers):
    db.values.insert_one(value_doc())
    db.goals.insert_one(goal_doc(_id="parent"))
    data = body(client.post("/users/u1/goals", headers=headers, json={
        "value_id": "v1", "parent_goal_id": "parent", "title": "Run", "weight": 3,
        "deadline": "2027-01-01T00:00:00"}))
    [created] = events(db, "goal_created")
    assert created["props"] == {"goal_id": data["_id"], "value_id": "v1", "has_deadline": True,
                                "from_template": False, "is_sub_goal": True}

    for _ in range(2):   # achieving twice is one event
        client.patch(f"/users/u1/goals/{data['_id']}", headers=headers, json={"achieved": True})
    client.patch("/users/u1/goals/parent", headers=headers, json={"title": "Renamed"})
    assert [e["props"] for e in events(db, "goal_achieved")] == [{"goal_id": data["_id"], "value_id": "v1"}]


@pytest.mark.parametrize("repeat, rule, expected", [(True, "bi-weekly", "biweekly"), (False, None, "none")])
def test_action_created(client, db, headers, repeat, rule, expected):
    db.goals.insert_one(goal_doc())
    payload = {"goal_id": "g1", "summary": "Run 5k", "type": "mid", "repeat": repeat, "notify": False,
               "google": False, "start_date": "2024-05-01T07:00:00", "end_date": "2024-08-01T08:00:00"}
    if rule:
        payload["repeat_rule"] = rule
    data = body(client.post("/users/u1/actions", headers=headers, json=payload))
    [event] = events(db, "action_created")
    assert event["props"] == {"action_id": data["_id"], "goal_id": "g1", "level": "mid", "repeat": expected}


def test_report_generated(client, db, headers):
    db.values.insert_many([value_doc(), value_doc(_id="v2", title="Work")])    # v2 has no goals
    db.goals.insert_one(goal_doc())
    db.actions.insert_one(action_doc())
    client.get("/users/u1/report", headers=headers)
    [event] = events(db, "report_generated")
    assert event["props"]["trigger"] == "manual" and event["props"]["insights"] >= 1


def test_every_server_event_is_instrumented_or_pending():
    """New server events in events.json must get a call site (or be listed as pending here)."""
    from analytics.events import EVENTS
    instrumented = {"user_signed_up", "user_logged_in", "email_verified", "value_created", "goal_created",
                    "goal_achieved", "action_created", "report_generated", "check_in_recorded",
                    "survey_answered", "survey_dismissed", "experiment_exposed", "data_imported"}
    pending = {"invite_sent": "I-06.12", "invite_accepted": "I-06.12",
               "subscription_started": "plan 10", "subscription_canceled": "plan 10"}
    server = {name for name, spec in EVENTS.items() if spec["source"] == "server"}
    assert server == instrumented | set(pending)
