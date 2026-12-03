"""Feature registry (I-07.01)."""
import subprocess
import sys
from pathlib import Path

import pytest

from rbac import features
from rbac.features import FEATURES, FeatureError, validate_features, validate_value


@pytest.mark.parametrize("key", sorted(FEATURES))
def test_every_key_is_well_formed(key):
    entry = FEATURES[key]
    assert features.KEY_RE.match(key), key
    assert entry["type"] in features.TYPES
    assert set(entry) <= {"type", "default", "period"}
    if entry["type"] == "bool":
        assert isinstance(entry["default"], bool) and "period" not in entry
    else:
        d = entry["default"]
        assert d is None or (isinstance(d, int) and not isinstance(d, bool) and d >= 0)
        assert entry.get("period", "day") in features.PERIODS


def test_registry_imports_without_a_database_or_app():
    src = Path(features.__file__).resolve().parents[1]
    code = "import sys; from rbac.features import FEATURES; assert 'flask' not in sys.modules and 'pymongo' not in sys.modules"
    subprocess.run([sys.executable, "-c", code], cwd=src, check=True)


def test_role_values_are_checked_against_the_registry():
    assert validate_value("social.enabled", {"enabled": True}) == {"enabled": True}
    assert validate_value("values.max", {"limit": None}) == {"limit": None}
    assert validate_value("values.max", {"limit": 25}) == {"limit": 25}
    for key, bad in [("social.enabled", {"limit": 3}), ("social.enabled", {"enabled": "yes"}),
                     ("values.max", {"enabled": True}), ("values.max", {"limit": -1}),
                     ("values.max", {"limit": True}), ("values.max", {"limit": 2, "x": 1}), ("values.max", 5)]:
        with pytest.raises(FeatureError):
            validate_value(key, bad)
    with pytest.raises(FeatureError, match="Unknown feature"):
        validate_value("social.enabeld", {"enabled": True})


def test_a_role_map_reports_every_error():
    out, errors = validate_features({"social.enabled": {"enabled": True}, "nope.x": {"enabled": True},
                                     "values.max": {"limit": "10"}})
    assert out == {"social.enabled": {"enabled": True}} and len(errors) == 2
    assert validate_features([]) == ({}, ["features must be an object."])


def test_public_registry_is_sorted_and_complete():
    reg = features.registry()
    assert [r["key"] for r in reg] == sorted(FEATURES)
    assert {"key": "suggestions.requests_per_day", "type": "limit", "default": 50, "period": "day"} in reg
