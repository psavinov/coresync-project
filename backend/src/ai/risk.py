"""Slip risk (I-16.14): how likely each action's next occurrence gets done, from the user's own check-ins. Pure
functions plus the weekly priors job.

Per action, the chance of doing the next occurrence is the mean of a Beta posterior:

* every past occurrence in the last WINDOW_DAYS counts as one observation, weighted by recency
  (`0.5 ** (age_days / HALF_LIFE_DAYS)`): done → success, skipped or missed → failure (an occurrence of today that isn't
  checked in yet doesn't count);
* the prior is the global done rate of actions with the same repeat rule (`ai_priors`, aggregate counts only, no user
  ids; DEFAULT_RATE until the job ran) with the strength of PRIOR_STRENGTH observations.

A weekday factor from the user's rhythm was tried and dropped: on the back-test (`ai/evals/slip_risk_backtest.py`) it
made the Brier score worse at every shrinkage tried; the weekday only appears in the sentence ("due on Monday").
Constants are the back-test's best (half-life 14/21/28/35 days × prior strength 2/4).

An action is **at risk** when that chance is below THRESHOLD, it had ≥ MIN_PAST occurrences in the window and it is due
again within HORIZON_DAYS (today included, if today's isn't checked in yet). No cross-user training: another user's
data only reaches anyone as one rate per repeat rule.
"""
import datetime as dt

from report.occurrences import _day, occurrences  # noqa: F401 (re-exported for the back-test)
from util.time_util import utcnow

WINDOW_DAYS = 56
HALF_LIFE_DAYS = 28
PRIOR_STRENGTH = 2.0
DEFAULT_RATE = 0.6
THRESHOLD = 0.4
MIN_PAST = 3
HORIZON_DAYS = 7
MAX_SHOWN = 2
PRIORS_COLLECTION = "ai_priors"
PRIORS_ID = "slip_risk"
PRIORS_MIN_OCCURRENCES = 50            # a repeat rule's global rate is used from this many occurrences on
RULES = ("daily", "weekly", "bi-weekly", "monthly", "yearly", "once")


def rule_of(action):
    return (action.get("repeat_rule") or "daily") if action.get("repeat") else "once"


def _statuses(logs):
    return {(log["action_id"], _day(log["occurrence_date"])): log.get("status") for log in logs}


def chance(action, statuses, today, prior_rate):
    """(probability, past) for the action's next occurrence in [today, today + HORIZON_DAYS), or (None, past) when it
    isn't due in that time. `past` = {"done", "expected"} over the window (unweighted, for the sentence)."""
    start = today - dt.timedelta(days=WINDOW_DAYS)
    past_days = [d for d in occurrences(action, start, today) if d < today or statuses.get((action["_id"], d))]
    upcoming = [d for d in occurrences(action, today, today + dt.timedelta(days=HORIZON_DAYS - 1))
                if not statuses.get((action["_id"], d))]
    done = sum(statuses.get((action["_id"], d)) == "done" for d in past_days)
    past = {"done": done, "expected": len(past_days)}
    if not upcoming:
        return None, past
    alpha, beta = PRIOR_STRENGTH * prior_rate, PRIOR_STRENGTH * (1 - prior_rate)
    for d in past_days:
        weight = 0.5 ** ((today - d).days / HALF_LIFE_DAYS)
        if statuses.get((action["_id"], d)) == "done":
            alpha += weight
        else:
            beta += weight
    return alpha / (alpha + beta), {**past, "next": upcoming[0]}


def at_risk(actions, logs, today, priors=None):
    """[{action_id, p, done, expected, next}] for at-risk actions, riskiest first (ties: id)."""
    statuses = _statuses(logs)
    rates = (priors or {}).get("rates") or {}
    found = []
    for action in actions:
        p, past = chance(action, statuses, today, rates.get(rule_of(action), DEFAULT_RATE))
        if p is None or past["expected"] < MIN_PAST or p >= THRESHOLD:
            continue
        found.append({"action_id": action["_id"], "p": round(p, 4), "done": past["done"],
                      "expected": past["expected"], "next": past["next"]})
    return sorted(found, key=lambda r: (r["p"], str(r["action_id"])))


def load_priors(db):
    return db[PRIORS_COLLECTION].find_one({"_id": PRIORS_ID}) or {}


def refresh_priors(db, today=None, now=None, max_users=5000):
    """Weekly job: the done rate of past occurrences per repeat rule over the last WINDOW_DAYS, across up to
    `max_users` users with check-ins. Stores counts and rates only (no user ids)."""
    from report.occurrences import aggregate
    from util.archive import ACTIVE
    now = now or utcnow()
    today = today or now.date()
    start = today - dt.timedelta(days=WINDOW_DAYS)
    end = today - dt.timedelta(days=1)
    totals = {rule: {"done": 0, "expected": 0} for rule in RULES}
    user_ids = db.action_logs.distinct("user_id", {"occurrence_date": {"$gte": start.isoformat()}})[:max_users]
    for user_id in user_ids:
        actions = list(db.actions.find({"user_id": user_id, **ACTIVE},
                                       {"repeat": 1, "repeat_rule": 1, "start_date": 1, "end_date": 1}))
        if not actions:
            continue
        logs = list(db.action_logs.find({"user_id": user_id, "occurrence_date": {"$gte": start.isoformat(),
                                                                                  "$lte": end.isoformat()}},
                                        {"action_id": 1, "occurrence_date": 1, "status": 1}))
        counts = aggregate(actions, logs, start, end)["actions"]
        for action in actions:
            row = totals[rule_of(action)] if rule_of(action) in totals else None
            if row is not None:
                row["done"] += counts[action["_id"]]["done"]
                row["expected"] += counts[action["_id"]]["expected"]
    rates = {rule: round(row["done"] / row["expected"], 4) for rule, row in totals.items()
             if row["expected"] >= PRIORS_MIN_OCCURRENCES}
    doc = {"rates": rates, "counts": totals, "users": len(user_ids), "window_days": WINDOW_DAYS, "updated_at": now}
    db[PRIORS_COLLECTION].update_one({"_id": PRIORS_ID}, {"$set": doc}, upsert=True)
    return doc
