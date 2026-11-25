import datetime
import json

import pytest
from pydantic import ValidationError

from db.model.action import Action, ActionUpdate
from db.model.goal import Goal, GoalUpdate
from db.model.notification import Notification, NotificationUpdate
from db.model.user import User, UserUpdate
from db.model.value import Value, ValueUpdate

USER = dict(name="n", email="e@x.com", source="CORESYNC", password="hash",
            agreed_with_terms=True, subscribed_to_news=False)
VALUE = dict(user_id="u", title="Family", weight=3, color="#fff")
GOAL = dict(user_id="u", value_id="v", title="t", weight=2)
ACTION = dict(user_id="u", goal_id="g", value_id="v", summary="s", type="min")
NOTIFICATION = dict(user_id="u", action_id="a", mode=1, expire_at=datetime.datetime(2024, 1, 1))


@pytest.mark.parametrize("model, data", [
    (User, USER), (Value, VALUE), (Goal, GOAL), (Action, ACTION), (Notification, NOTIFICATION),
])
def test_models_generate_unique_ids(model, data):
    assert model(**data).id != model(**data).id


def test_to_json_uses_alias_and_hides_password():
    out = json.loads(User(**USER, _id="abc").to_json())
    assert out["_id"] == "abc"
    assert "password" not in out
    assert out["email"] == "e@x.com"


def test_to_bson_drops_id_and_none():
    bson = Goal(**GOAL, _id="g").to_bson()
    assert "_id" not in bson
    assert "deadline" not in bson and "min" not in bson
    assert bson["title"] == "t"


def test_to_bson_keeps_password_for_storage():
    assert User(**USER).to_bson()["password"] == "hash"


def test_populate_by_name_accepts_field_name():
    assert Value(**VALUE, id="x").id == "x"


@pytest.mark.parametrize("model, data, missing", [
    (User, USER, "email"), (Value, VALUE, "color"), (Goal, GOAL, "weight"),
    (Action, ACTION, "type"), (Notification, NOTIFICATION, "expire_at"),
])
def test_required_fields(model, data, missing):
    payload = {k: v for k, v in data.items() if k != missing}
    with pytest.raises(ValidationError):
        model(**payload)


def test_dates_default_to_now():
    before = datetime.datetime.utcnow()
    value = Value(**VALUE)
    assert value.create_date >= before
    assert value.last_modified_date >= before


def test_action_defaults():
    action = Action(**ACTION)
    assert action.repeat is False and action.notify is False and action.google is False
    assert action.start_date is None and action.repeat_rule is None


def test_goal_parses_iso_deadline():
    assert Goal(**GOAL, deadline="2024-06-01T00:00:00").deadline == datetime.datetime(2024, 6, 1)


def test_user_update_accepts_partial_payload():
    assert UserUpdate(name="new").name == "new"


def test_value_update_accepts_partial_payload():
    assert ValueUpdate(weight=4).weight == 4


def test_goal_update_partial_does_not_touch_achieved():
    assert "achieved" not in GoalUpdate(weight=2).to_bson()


def test_goal_update_partial_does_not_touch_deadline():
    assert "deadline" not in GoalUpdate(weight=2).to_bson()


def test_action_update_partial_only_sets_given_fields():
    bson = ActionUpdate(summary="x").to_update_bson()
    assert set(bson) == {"summary", "last_modified_date"}


def test_update_bson_keeps_explicit_null_for_nullable_fields():
    assert GoalUpdate(deadline=None).to_update_bson()["deadline"] is None


@pytest.mark.parametrize("model, field", [
    (UserUpdate, "name"), (UserUpdate, "email"), (ValueUpdate, "title"),
    (GoalUpdate, "achieved"), (ActionUpdate, "summary"),
])
def test_update_models_reject_null_for_required_fields(model, field):
    with pytest.raises(ValidationError, match="cannot be null"):
        model(**{field: None})


@pytest.mark.parametrize("mode", [1, 2])
def test_notification_update_accepts_known_modes(mode):
    assert NotificationUpdate(mode=mode).mode == mode


@pytest.mark.parametrize("mode", [0, 3, "1", None])
def test_notification_update_rejects_unknown_modes(mode):
    with pytest.raises(ValidationError):
        NotificationUpdate(mode=mode)


def test_user_defaults_for_new_security_fields():
    user = User(**{**USER, "password": None})
    assert user.email_verified is False and user.token_version == 0
    assert "token_version" not in json.loads(user.to_json())


def test_value_weight_is_bounded():
    with pytest.raises(ValidationError):
        Value(**{**VALUE, "weight": 99})


def test_action_type_is_enum():
    with pytest.raises(ValidationError):
        Action(**{**ACTION, "type": "anything"})


def test_user_email_is_validated():
    with pytest.raises(ValidationError):
        User(**{**USER, "email": "not-an-email"})
