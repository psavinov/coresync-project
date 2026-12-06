"""The admin KPI dashboard's data (I-14.07, plans/14 §14.1): `metrics_daily` (I-14.06) flattened to one row per day.

Columns are fixed and documented here, so the CSV for investor updates keeps a stable shape. Rates are 0–1 floats,
`None` (empty in CSV) where a value isn't known yet (e.g. D30 retention of a cohort less than 31 days old).
"""
import csv
import datetime
import io

from analytics.metrics import COLLECTION

MAX_DAYS = 400
DEFAULT_DAYS = 30

# (column, path in the metrics document, description)
COLUMNS = [
    ("date", ("_id",), "UTC day"),
    ("complete", ("complete",), "the day is over (otherwise: so far today)"),
    ("signups", ("signups",), "sign-ups (all, incl. without analytics consent)"),
    ("dau", ("active", "dau"), "daily active users (consenting)"),
    ("wau", ("active", "wau"), "weekly active users"),
    ("mau", ("active", "mau"), "monthly active users"),
    ("follow_through_users_7d", ("north_star", "follow_through_users_7d"), "north star: users with a done check-in in 7 days"),
    ("check_ins_7d", ("engagement", "check_ins_7d"), "check-ins in 7 days"),
    ("check_ins_per_wau", ("engagement", "check_ins_per_wau"), "check-ins per weekly active user"),
    ("follow_through_rate_7d", ("outcome", "follow_through_rate_7d"), "done / answered check-ins in 7 days"),
    ("goals_achieved", ("outcome", "goals_achieved"), "goals achieved on the day"),
    ("cohort_size", ("cohort", "size"), "consenting users who signed up on the day"),
    ("activation_rate", ("cohort", "activation_rate"), "cohort share activated within 24 h"),
    ("retention_d1", ("cohort", "retention_rate", "d1"), "cohort share active on day 1"),
    ("retention_d7", ("cohort", "retention_rate", "d7"), "cohort share active on day 7"),
    ("retention_d30", ("cohort", "retention_rate", "d30"), "cohort share active on day 30"),
    ("nps_responses", ("surveys", "nps", "responses"), "NPS answers"),
    ("nps_score", ("surveys", "nps", "score"), "NPS (% promoters − % detractors)"),
    ("csat_mean", ("surveys", "csat", "mean"), "CSAT mean (1–5)"),
    ("ai_shown_7d", ("ai", "shown_7d"), "AI drafts shown in 7 days (I-16.11)"),
    ("ai_acceptance_rate_7d", ("ai", "acceptance_rate_7d"), "accepted / shown AI drafts (goal sharpening, custom-value ideas), 7 days"),
    ("ai_acceptance_goal_sharpening_7d", ("ai", "by_use_case", "goal_sharpening", "acceptance_rate"), "accepted / shown goal-sharpening drafts, 7 days"),
    ("ai_acceptance_custom_value_ideas_7d", ("ai", "by_use_case", "custom_value_ideas", "acceptance_rate"), "accepted / shown custom-value drafts, 7 days"),
    ("ai_helpful_rate_7d", ("ai", "helpful_rate_7d"), "thumbs up / all thumbs on AI drafts, 7 days"),
    ("subscriptions_started", ("revenue", "subscriptions_started"), "subscriptions started (plan 10)"),
    ("subscriptions_canceled", ("revenue", "subscriptions_canceled"), "subscriptions canceled (plan 10)"),
]


def _get(doc, path):
    for key in path:
        if not isinstance(doc, dict):
            return None
        doc = doc.get(key)
    return doc


def date_range(args, today=None):
    """(first, last) dates from `from` / `to` (YYYY-MM-DD) or `days`; raises ValueError on bad input."""
    today = today or datetime.datetime.now(datetime.timezone.utc).date()
    last = datetime.date.fromisoformat(args["to"]) if args.get("to") else today
    if args.get("from"):
        first = datetime.date.fromisoformat(args["from"])
    else:
        first = last - datetime.timedelta(days=int(args.get("days", DEFAULT_DAYS)) - 1)
    if first > last:
        raise ValueError("`from` is after `to`")
    if (last - first).days >= MAX_DAYS:
        raise ValueError(f"at most {MAX_DAYS} days")
    return first, last


def rows(db, first, last):
    docs = db[COLLECTION].find({"_id": {"$gte": first.isoformat(), "$lte": last.isoformat()}}).sort("_id", 1)
    return [{name: _get(doc, path) for name, path, _ in COLUMNS} for doc in docs]


def to_csv(items):
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow([name for name, _, _ in COLUMNS])
    for row in items:
        writer.writerow(["" if row[name] is None else row[name] for name, _, _ in COLUMNS])
    return out.getvalue()
