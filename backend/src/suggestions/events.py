"""Suggestion events and popularity (I-03.10, plans/03 §3.3, §3.5 "Ranking v1").

The app reports which suggestions it `shown`, and which the user `accepted` or `dismissed`
(`POST /users/{id}/suggestions/events`). Events are kept 180 days (TTL index). A nightly job turns them into a
Bayesian-smoothed acceptance rate per template:

    score = (accepted + M * prior) / (shown + M)

where `prior` is the acceptance rate of all templates of that kind and M = PRIOR_WEIGHT pseudo-views, so a
template accepted 2 times out of 2 doesn't jump above one accepted 300 times out of 600. Counts are distinct
users, so one person reloading a screen can't push a template up. `popularity` = round(score × 1000).
"""
from suggestions import repository
from util.time_util import utcnow

KINDS = {"value": "value_templates", "goal": "goal_templates", "action": "action_templates"}
EVENTS = ("shown", "accepted", "dismissed")
MAX_BATCH = 100
PRIOR_WEIGHT = 20
DEFAULT_PRIOR = 0.1     # before anything was ever shown


class EventError(ValueError):
    pass


def parse_batch(body):
    """Request body → [{kind, template_id, event, lang}]; EventError for anything malformed."""
    events = body.get("events") if isinstance(body, dict) else None
    if not isinstance(events, list) or not events:
        raise EventError("events must be a non-empty list.")
    if len(events) > MAX_BATCH:
        raise EventError(f"At most {MAX_BATCH} events per request.")
    out = []
    for item in events:
        if not isinstance(item, dict):
            raise EventError("Each event must be an object.")
        kind, event, template_id = item.get("kind"), item.get("event"), item.get("template_id")
        if kind not in KINDS:
            raise EventError(f"kind must be one of: {', '.join(KINDS)}.")
        if event not in EVENTS:
            raise EventError(f"event must be one of: {', '.join(EVENTS)}.")
        if not isinstance(template_id, str) or not 0 < len(template_id) <= 150:
            raise EventError("template_id is required.")
        out.append({"kind": kind, "template_id": template_id, "event": event,
                    "lang": repository.resolve_lang(item.get("lang"))})
    return out


def record(db, user_id, events, now=None):
    """Store the events that name an existing template. Returns (recorded, ignored)."""
    now = now or utcnow()
    known = {}
    for kind, collection in KINDS.items():
        wanted = {e["template_id"] for e in events if e["kind"] == kind}
        known[kind] = {d["_id"] for d in db[collection].find({"_id": {"$in": list(wanted)}}, {"_id": 1})} if wanted else set()
    docs = [{**e, "user_id": user_id, "at": now} for e in events if e["template_id"] in known[e["kind"]]]
    if docs:
        db.suggestion_events.insert_many(docs)
    return len(docs), len(events) - len(docs)


def dismissed_by(db, user_id, kind):
    """Template ids this user dismissed (within the 180-day TTL)."""
    return set(db.suggestion_events.distinct("template_id", {"user_id": user_id, "kind": kind, "event": "dismissed"}))


def smoothed(accepted, shown, prior, weight=PRIOR_WEIGHT):
    shown = max(shown, accepted)
    return (accepted + weight * prior) / (shown + weight)


def _distinct_users(db, kind):
    """{template_id: {event: number of distinct users}} for one kind."""
    counts = {}
    for row in db.suggestion_events.aggregate([
            {"$match": {"kind": kind}},
            {"$group": {"_id": {"t": "$template_id", "e": "$event"}, "users": {"$addToSet": "$user_id"}}}]):
        counts.setdefault(row["_id"]["t"], {})[row["_id"]["e"]] = len(row["users"])
    return counts


def update_popularity(db, now=None):
    """Recompute `popularity` and `acceptance` on every template. Returns {kind: templates changed}.

    `updated_at` moves only on templates whose popularity changed, so the read cache reloads (I-03.06)."""
    now = now or utcnow()
    changed = {}
    for kind, collection in KINDS.items():
        counts = _distinct_users(db, kind)
        total_shown = sum(max(c.get("shown", 0), c.get("accepted", 0)) for c in counts.values())
        total_accepted = sum(c.get("accepted", 0) for c in counts.values())
        prior = total_accepted / total_shown if total_shown else DEFAULT_PRIOR
        changed[kind] = 0
        for doc in db[collection].find({}, {"popularity": 1, "acceptance": 1}):
            c = counts.get(doc["_id"], {})
            score = smoothed(c.get("accepted", 0), c.get("shown", 0), prior)
            acceptance = {"shown": c.get("shown", 0), "accepted": c.get("accepted", 0),
                          "dismissed": c.get("dismissed", 0), "score": round(score, 4)}
            popularity = round(score * 1000)
            if doc.get("popularity") == popularity and doc.get("acceptance") == acceptance:
                continue
            update = {"acceptance": acceptance, "popularity": popularity}
            if doc.get("popularity") != popularity:
                update["updated_at"] = now
            db[collection].update_one({"_id": doc["_id"]}, {"$set": update})
            changed[kind] += 1
    return changed


# Before PRIOR_WEIGHT or the ranking order is tuned (I-03.17 step 3) there must be enough distinct-user views:
# at least this many templates of a kind, each shown to at least PRIOR_WEIGHT users.
TUNING_MIN_TEMPLATES = 30


def acceptance_report(db, top=10):
    """Read-only summary of suggestion events for tuning the ranking. {kind: {...}}; nothing is written."""
    report = {}
    for kind, collection in KINDS.items():
        counts = _distinct_users(db, kind)
        total_shown = sum(max(c.get("shown", 0), c.get("accepted", 0)) for c in counts.values())
        total_accepted = sum(c.get("accepted", 0) for c in counts.values())
        total_dismissed = sum(c.get("dismissed", 0) for c in counts.values())
        prior = total_accepted / total_shown if total_shown else DEFAULT_PRIOR
        templates = db[collection].count_documents({"active": {"$ne": False}})
        rows = []
        for template_id, c in counts.items():
            shown = max(c.get("shown", 0), c.get("accepted", 0))
            rows.append({"template_id": template_id, "shown": shown, "accepted": c.get("accepted", 0),
                         "dismissed": c.get("dismissed", 0),
                         "score": round(smoothed(c.get("accepted", 0), shown, prior), 4)})
        seasoned = [r for r in rows if r["shown"] >= PRIOR_WEIGHT]
        seasoned.sort(key=lambda r: (-r["score"], r["template_id"]))
        report[kind] = {
            "templates": templates, "shown_templates": len(rows), "seasoned_templates": len(seasoned),
            "shown": total_shown, "accepted": total_accepted, "dismissed": total_dismissed,
            "prior": round(prior, 4), "ready_to_tune": len(seasoned) >= TUNING_MIN_TEMPLATES,
            "best": seasoned[:top], "worst": seasoned[::-1][:top],
            "most_dismissed": sorted(rows, key=lambda r: (-r["dismissed"], r["template_id"]))[:top] if rows else [],
        }
    return report
