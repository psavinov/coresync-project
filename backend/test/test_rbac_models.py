"""RBAC models validated against the feature registry (I-07.02)."""
import datetime

import pytest
from pydantic import ValidationError

from rbac.models import Assignment, FeatureGrant, RbacSettings, Role

NOW = datetime.datetime(2026, 12, 3, 12, 0)


def role(**kw):
    return Role(**{"_id": "premium", "name": "Premium", **kw})


def test_a_role_keeps_valid_grants_and_round_trips_to_bson():
    r = role(features={"social.enabled": {"enabled": True}, "values.max": {"limit": None},
                       "social.invites_per_week": FeatureGrant(limit=20)})
    assert r.features == {"social.enabled": {"enabled": True}, "values.max": {"limit": None},
                          "social.invites_per_week": {"limit": 20}}
    assert r.grant("values.max") == FeatureGrant(limit=None) and r.grant("social.chat") is None
    doc = r.to_bson()
    assert doc["_id"] == "premium" and Role(**doc) == r


@pytest.mark.parametrize("features", [
    {"social.enabeld": {"enabled": True}},          # unknown key
    {"social.enabled": {"limit": 3}},               # wrong type for a bool
    {"values.max": {"enabled": True}},              # wrong type for a limit
    {"values.max": {"limit": -1}},
    {"values.max": {"limit": "10"}},
    "not a map",
])
def test_unknown_features_or_wrong_types_are_validation_errors(features):
    with pytest.raises(ValidationError):
        role(features=features)


def test_every_error_is_reported_at_once():
    with pytest.raises(ValidationError) as exc:
        role(features={"nope.a": {"enabled": True}, "values.max": {"limit": "x"}})
    assert "nope.a" in str(exc.value) and "values.max" in str(exc.value)


def test_role_ids_extra_fields_and_staff_roles():
    for bad in ("", "Premium", "1x", "a" * 41, "has space"):
        with pytest.raises(ValidationError):
            Role(_id=bad, name="x")
    with pytest.raises(ValidationError):
        role(colour="gold")                            # unknown field
    with pytest.raises(ValidationError):
        Role(_id="admin", name="Admin", assignable_by_billing=True)


def test_assignments():
    a = Assignment(user_id="u1", role="premium", source="billing", granted_at=NOW,
                   expires_at=NOW + datetime.timedelta(days=30))
    assert a.is_active(NOW) and not a.is_active(NOW + datetime.timedelta(days=31))
    assert not a.model_copy(update={"revoked_at": NOW}).is_active(NOW)
    with pytest.raises(ValidationError):
        Assignment(user_id="u1", role="admin", source="billing")
    with pytest.raises(ValidationError):
        Assignment(user_id="u1", role="premium", source="stripe")
    with pytest.raises(ValidationError):
        Assignment(user_id="u1", role="premium", granted_at=NOW, expires_at=NOW)
    with pytest.raises(ValidationError):
        Assignment(user_id="u1", role="premium", revoked_by="admin1")


def test_settings_default_role():
    assert RbacSettings().to_bson() == {"_id": "global", "default_role": "free", "version": 1}
    with pytest.raises(ValidationError):
        RbacSettings(default_role="Not A Role")
