"""Analytics event schema and validation (plans/11 I-14.01).

`validate_event(name, props, source=None)` returns the cleaned props or raises
EventSchemaError. Anything not in `events.json` is rejected, and property values
can only be ids, slugs, counts, booleans or listed enum values, so personal data
(titles, notes, emails, names) can't be tracked by accident.
"""
import json
import os
import re

SCHEMA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "events.json")
with open(SCHEMA_FILE, encoding="utf-8") as fh:
    EVENTS = json.load(fh)["events"]

_ID = re.compile(r"^[A-Za-z0-9-]{1,64}$")
_KEY = re.compile(r"^[a-z0-9][a-z0-9._-]{0,99}$")
MAX_COUNT = 1_000_000


class EventSchemaError(ValueError):
    pass


def _check(kind, value):
    if isinstance(kind, list):
        return value in kind
    if kind == "bool":
        return isinstance(value, bool)
    if kind == "count":
        return isinstance(value, int) and not isinstance(value, bool) and 0 <= value <= MAX_COUNT
    if kind == "id":
        return isinstance(value, str) and bool(_ID.match(value))
    if kind == "key":
        return isinstance(value, str) and bool(_KEY.match(value))
    raise EventSchemaError(f"unknown property type {kind!r}")


def validate_event(name, props=None, source=None):
    spec = EVENTS.get(name)
    if spec is None:
        raise EventSchemaError(f"unknown event {name!r}")
    if source is not None and spec["source"] != source:
        raise EventSchemaError(f"{name!r} is a {spec['source']} event")
    props = props or {}
    if not isinstance(props, dict):
        raise EventSchemaError("props must be an object")
    unknown = set(props) - set(spec["props"])
    if unknown:
        raise EventSchemaError(f"{name}: unknown properties {sorted(unknown)}")
    for prop, kind in spec["props"].items():
        if prop in props and not _check(kind, props[prop]):
            raise EventSchemaError(f"{name}.{prop}: invalid value")
    return dict(props)
