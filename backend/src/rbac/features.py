"""Feature registry (I-07.01, plans/07 §7.3).

Every gated capability is listed here once. Roles (DB, I-07.02+) only set values for these keys; the admin API
rejects unknown keys and wrong value types, so a typo can't silently grant nothing. When no role defines a feature,
its `default` applies (least privilege).

* `bool`  — on/off; role value `{"enabled": bool}`; roles merge with OR.
* `limit` — a count; role value `{"limit": int | None}` (None = unlimited); roles merge with max, None wins.
  `period` ("day" | "week" | "month") makes it a rate that resets; without it the limit is a total.

Importable without a database or Flask app.
"""
import re

TYPES = ("bool", "limit")
PERIODS = ("day", "week", "month")
KEY_RE = re.compile(r"^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+$")

FEATURES = {
    # reports (plan 2)
    "reports.enabled":                {"type": "bool",  "default": True},
    "reports.history.max_snapshots":  {"type": "limit", "default": 4},
    "reports.history.max_age_days":   {"type": "limit", "default": 30},
    "reports.auto_weekly":            {"type": "bool",  "default": False},
    "reports.compare":                {"type": "bool",  "default": False},
    "reports.simulator":              {"type": "bool",  "default": False},   # RP-04: "Try it yourself" (RI-002)
    # suggestions (plan 3)
    "suggestions.values":             {"type": "bool",  "default": True},
    "suggestions.goals":              {"type": "bool",  "default": True},
    "suggestions.goals_shown":        {"type": "limit", "default": 5},      # goal ideas per request (I-07.14)
    "suggestions.actions":            {"type": "bool",  "default": False},
    "suggestions.requests_per_day":   {"type": "limit", "default": 50, "period": "day"},
    "suggestions.ai":                 {"type": "bool",  "default": False},
    # AI coaching (plan 16): every fresh AI draft counts; cache hits and safety answers don't (I-16.04)
    "ai.requests_per_day":            {"type": "limit", "default": 0, "period": "day"},
    "ai.coaching":                    {"type": "bool",  "default": False},   # I-16.13/14/15: best times, slip risk, reflection
    # social (plan 6)
    "social.enabled":                 {"type": "bool",  "default": False},
    "social.invites_per_week":        {"type": "limit", "default": 3, "period": "week"},
    "social.chat":                    {"type": "bool",  "default": False},
    "social.max_contacts":            {"type": "limit", "default": 10},
    "social.match_pages_per_day":     {"type": "limit", "default": 3, "period": "day"},     # I-06.09: Discover pages
    # planning
    "values.max":                     {"type": "limit", "default": 10},
    "goals.max_per_value":            {"type": "limit", "default": None},
    "actions.google_calendar":        {"type": "bool",  "default": True},
    # integrations (plan 15)
    "integrations.webhooks":          {"type": "bool",  "default": False},   # I-15.13: Premium
    # staff
    "admin.access":                   {"type": "bool",  "default": False},
    "moderation.access":              {"type": "bool",  "default": False},
}


# B-079: English names for the on/off features, used in the 403 message API clients see ("Webhooks: available on
# Premium."). The same names as the web app's `errors:plan.features`, which localizes them from `feature` itself.
LABELS = {
    "reports.enabled": "Reports",
    "reports.auto_weekly": "The automatic weekly report",
    "reports.compare": "Comparing reports",
    "reports.simulator": "Trying changes in the report",
    "suggestions.values": "Value ideas",
    "suggestions.goals": "Goal ideas",
    "suggestions.actions": "Action ideas",
    "suggestions.ai": "AI suggestions",
    "ai.coaching": "AI coaching on Today",
    "social.enabled": "Sharing with friends",
    "social.chat": "Chat",
    "actions.google_calendar": "Google Calendar export",
    "integrations.webhooks": "Webhooks",
}


class FeatureError(ValueError):
    pass


def spec(key):
    """The registry entry for `key`; FeatureError for an unknown key."""
    try:
        return FEATURES[key]
    except KeyError:
        raise FeatureError(f"Unknown feature: {key}") from None


def default(key):
    return spec(key)["default"]


def validate_value(key, value):
    """Check a role's value for one feature ({"enabled": bool} or {"limit": int|None}); returns it normalised."""
    kind = spec(key)["type"]
    if not isinstance(value, dict):
        raise FeatureError(f"{key}: value must be an object.")
    if kind == "bool":
        if set(value) != {"enabled"} or not isinstance(value["enabled"], bool):
            raise FeatureError(f"{key}: expected {{\"enabled\": true|false}}.")
        return {"enabled": value["enabled"]}
    limit = value.get("limit", 0) if set(value) == {"limit"} else "invalid"
    if limit is not None and (isinstance(limit, bool) or not isinstance(limit, int) or limit < 0):
        raise FeatureError(f"{key}: expected {{\"limit\": <non-negative integer> | null}}.")
    return {"limit": limit}


def validate_features(features):
    """Validate a role's whole `features` map. Returns (normalised, errors)."""
    if not isinstance(features, dict):
        return {}, ["features must be an object."]
    out, errors = {}, []
    for key, value in features.items():
        try:
            out[key] = validate_value(key, value)
        except FeatureError as exc:
            errors.append(str(exc))
    return out, errors


def registry():
    """Public view for `GET /admin/features` and the frontend: [{key, type, default, period?}] sorted by key."""
    return [{"key": k, **v} for k, v in sorted(FEATURES.items())]
