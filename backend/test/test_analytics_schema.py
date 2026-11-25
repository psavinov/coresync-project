"""Analytics event schema (plans/11 I-14.01)."""
import json
import os

import pytest

from analytics.events import EVENTS, SCHEMA_FILE, EventSchemaError, validate_event

FRONTEND_COPY = os.path.join(os.path.dirname(__file__), "..", "..", "frontend", "coresync", "src", "analytics",
                             "events.json")


def test_frontend_copy_is_identical():
    with open(SCHEMA_FILE) as a, open(FRONTEND_COPY) as b:
        assert json.load(a) == json.load(b), "copy backend/src/analytics/events.json to the frontend"


def test_schema_only_uses_safe_types():
    for name, spec in EVENTS.items():
        assert spec["source"] in ("server", "client"), name
        for prop, kind in spec["props"].items():
            assert isinstance(kind, list) or kind in ("id", "key", "count", "bool"), (name, prop)
            assert not any(word in prop for word in ("title", "name", "email", "note", "text", "summary")), prop


@pytest.mark.parametrize("name, props", [
    ("goal_created", {"goal_id": "g-1", "value_id": "v-1", "has_deadline": True, "from_template": False}),
    ("check_in_recorded", {"action_id": "a1", "status": "done"}),
    ("suggestion_accepted", {"kind": "goal", "template_id": "family.weekly-family-dinner"}),
    ("email_verified", {}),
])
def test_valid_events(name, props):
    assert validate_event(name, props) == props


@pytest.mark.parametrize("name, props, error", [
    ("goal_renamed", {}, "unknown event"),
    ("goal_created", {"goal_title": "Run a marathon"}, "unknown properties"),
    ("check_in_recorded", {"status": "maybe"}, "invalid value"),
    ("goal_created", {"goal_id": "has spaces and is free text"}, "invalid value"),
    ("onboarding_completed", {"values": -1}, "invalid value"),
    ("onboarding_completed", {"values": True}, "invalid value"),
    ("goal_created", {"has_deadline": "yes"}, "invalid value"),
    ("suggestion_shown", {"template_id": "Family Dinner!"}, "invalid value"),
    ("goal_created", ["not", "a", "dict"], "must be an object"),
])
def test_invalid_events(name, props, error):
    with pytest.raises(EventSchemaError, match=error):
        validate_event(name, props)


def test_source_is_enforced():
    with pytest.raises(EventSchemaError, match="server event"):
        validate_event("user_signed_up", {"method": "password"}, source="client")
    validate_event("onboarding_step_viewed", {"step": "pick-values"}, source="client")
