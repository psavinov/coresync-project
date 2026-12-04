"""Derived profile signals (I-05.20, plans/05 §5.4): `profiles.derived`, computed, never user-editable.

    top_values      template keys of the user's 5 highest-weight active values (own-wording values have none)
    focus_areas     catalogue categories of those values, most weight first (≤ 10)
    age_bracket     from users.date_of_birth (18–24, 25–34, …); the exact date is never shown
    streak_days     consecutive local days with at least one "done" check-in, ending today (or yesterday, so the
                    streak doesn't drop to 0 before today's check-in)
    goals_achieved  goals marked achieved (archived ones excluded)

When it runs:

* **Debounced after changes.** A successful write to values, goals, check-ins, onboarding or the account (date of
  birth) marks the profile (`derived_due_at = now + DEBOUNCE_SECONDS`, kept if already set, so a burst of edits is
  one recompute). `jobs/derived.recompute_due_profiles` (every minute) recomputes every due profile. So a change
  shows within DEBOUNCE_SECONDS + 1 minute.
* **Nightly** (`recompute_all_profiles`): birthdays move age brackets and missed days end streaks.

The marking happens in one `after_request` hook (`register`), keyed on the route, so new endpoints under those paths
are covered without touching each controller.
"""
import datetime as dt
import logging

from flask import g, request

from db.model.profile import age_bracket
from util.time_util import utcnow

log = logging.getLogger(__name__)

COLLECTION = "profiles"
DEBOUNCE_SECONDS = 30
TOP_VALUES = 5
MAX_FOCUS_AREAS = 10
MAX_STREAK_DAYS = 3660
WATCHED_RULES = ("/users/<user_id>/values", "/users/<user_id>/goals", "/users/<user_id>/actions/<action_id>/logs",
                 "/users/<user_id>/onboarding", "/users/<user_id>/profile")   # profile: opt-in needs fresh top values
MUTATING = {"POST", "PUT", "PATCH", "DELETE"}


# --- computing -------------------------------------------------------------------------------------------------------

def _local_today(user, now):
    from util.reminder_schedule import user_timezone
    return now.replace(tzinfo=dt.timezone.utc).astimezone(user_timezone(user)).date()


def streak(done_dates, today):
    """Consecutive days with a check-in ending today, or yesterday when today has none yet."""
    days = set(done_dates)
    day = today if today in days else today - dt.timedelta(days=1)
    count = 0
    while day in days and count < MAX_STREAK_DAYS:
        count += 1
        day -= dt.timedelta(days=1)
    return count


def compute(db, user_id, now=None):
    """The `derived` sub-document for one user (None if the user is gone)."""
    now = now or utcnow()
    user = db.users.find_one({"_id": user_id}, {"date_of_birth": 1, "timezone": 1})
    if user is None:
        return None
    active = {"user_id": user_id, "archived_at": None}
    values = list(db["values"].find(active, {"template_key": 1, "weight": 1}).sort(
        [("weight", -1), ("position", 1), ("_id", 1)]))
    keyed = [v for v in values if v.get("template_key")]
    top_values = []
    for value in keyed:
        if value["template_key"] not in top_values:
            top_values.append(value["template_key"])
        if len(top_values) == TOP_VALUES:
            break

    categories = {t["_id"]: t.get("category") for t in db.value_templates.find(
        {"_id": {"$in": [v["template_key"] for v in keyed]}}, {"category": 1})}
    weight_by_category = {}
    for value in keyed:
        category = categories.get(value["template_key"])
        if category:
            weight_by_category[category] = weight_by_category.get(category, 0) + (value.get("weight") or 0)
    focus_areas = [c for c, _ in sorted(weight_by_category.items(), key=lambda kv: (-kv[1], kv[0]))][:MAX_FOCUS_AREAS]

    today = _local_today(user, now)
    since = (today - dt.timedelta(days=MAX_STREAK_DAYS)).isoformat()
    done = set()
    for log_ in db.action_logs.find({"user_id": user_id, "status": "done", "occurrence_date": {"$gte": since}},
                                    {"occurrence_date": 1}):
        try:
            done.add(dt.date.fromisoformat(log_["occurrence_date"]))
        except (TypeError, ValueError):
            continue

    return {
        "top_values": top_values,
        "focus_areas": focus_areas,
        "age_bracket": age_bracket(user.get("date_of_birth"), today),
        "streak_days": streak(done, today),
        "goals_achieved": db.goals.count_documents({**active, "achieved": True}),
    }


def recompute(db, user_id, now=None):
    """Store fresh derived signals and clear the due mark. Returns them (None without a user or profile)."""
    derived = compute(db, user_id, now)
    if derived is None:
        return None
    result = db[COLLECTION].update_one({"_id": user_id}, {"$set": {"derived": derived, "derived_at": now or utcnow()},
                                                          "$unset": {"derived_due_at": ""}})
    if result.matched_count:
        from social.matching import mark_due       # I-06.08: fresh signals → the match list follows (debounced)
        mark_due(db, user_id, now)
    return derived if result.matched_count else None


# --- debounce ----------------------------------------------------------------------------------------------------------

def mark_dirty(db, user_id, now=None):
    """Due in DEBOUNCE_SECONDS unless already due (then the earlier time stands: edits in a burst share a run)."""
    due = (now or utcnow()) + dt.timedelta(seconds=DEBOUNCE_SECONDS)
    db[COLLECTION].update_one({"_id": user_id, "derived_due_at": None}, {"$set": {"derived_due_at": due}})


def due_user_ids(db, now=None, limit=500):
    return [p["_id"] for p in db[COLLECTION].find({"derived_due_at": {"$lte": now or utcnow()}}, {"_id": 1})
            .sort("derived_due_at", 1).limit(limit)]


def _watched():
    from util.api_version import canonical_rule
    rule = canonical_rule(request.url_rule.rule) if request.url_rule else ""
    if rule == "/users/<user_id>/profile/preview":
        return False                                              # a dry run, nothing changed
    return request.method in MUTATING and (rule == "/users/<user_id>" and request.method == "PATCH"
                                           or any(rule.startswith(prefix) for prefix in WATCHED_RULES))


def register(app):
    @app.after_request
    def _mark_derived_dirty(response):
        try:
            user = getattr(g, "current_user", None)
            if user and response.status_code < 400 and _watched():
                from db.connection import get_db
                mark_dirty(get_db(), user["_id"])
        except Exception:                       # never break the response over a cache mark
            log.exception("could not mark derived profile signals as due")
        return response
