"""Daily product metrics from raw analytics events → `metrics_daily` (I-14.06, plans/14 §14.1).

One document per UTC day, `_id` "YYYY-MM-DD", recomputed from the `events` collection only (so it can always be
rebuilt: `compute_day(db, day)` is a pure function of the events). Jobs (jobs/analytics.py): nightly for the last
`BACKFILL_DAYS` days, so D30 retention fills in once the day has passed; hourly for today.

Who counts as a user: events with a `u:` actor, i.e. users who gave analytics consent (I-14.05). Events without an
actor (no consent) only count in the plain event totals (`events`, `signups`, `signups_by_method`). Anonymous
`a:` actors (client events before login) are not users. A user's actor changes when the analytics salt rotates;
`actor_links` maps every actor of a consenting user to one key using the salts still kept (SALT_OVERLAP), in memory
only — nothing linking actors to user ids is stored.

Definitions (rolling windows end on the day, inclusive):

* `north_star.follow_through_users_7d` — users with ≥ 1 `check_in_recorded` (status done) in the 7 days.
* `active.dau / wau / mau` — users with any event on the day / in 7 / in 30 days.
* `engagement.check_ins_per_wau` — check-ins (done + skipped) in 7 days / WAU; `report_views_7d`.
* `outcome.follow_through_rate_7d` — done / (done + skipped) check-ins in 7 days (planned actions that got an
  answer; unanswered occurrences have no event yet); `goals_achieved` on the day.
* `cohort` — users whose `user_signed_up` is on this day:
  * `activated_24h` — within 24 h of sign-up: ≥ 3 `value_created`, ≥ 1 `goal_created`, ≥ 1 `action_created`
    (plan 3/4 onboarding target; "goal with targets" is not in the event schema, so any goal counts);
  * `retained` d1 / d7 / d30 — any event on sign-up day + N; `None` until that day is over;
  * `funnel_7d` — users reaching each step within 7 days of sign-up (email verified, value, goal, action,
    check-in done); `None` until the 7 days are over.
* `surveys` (I-14.13) — answers on the day: NPS promoters (9–10) / passives / detractors (0–6) and
  score = %promoters − %detractors; CSAT responses and mean (1–5); dismissals.
* `ai` (I-16.11) — AI drafts in the 7 days, from the client events (all of them, consent or not: no user is
  identified): shown / accepted / dismissed / rated up / down, overall and `by_use_case`. `acceptance_rate_7d` =
  accepted / shown over the use cases that can be accepted (goal sharpening, custom-value ideas);
  `helpful_rate_7d` = up / (up + down) over all use cases.
* `revenue` — `subscription_started` (and trials) / `subscription_canceled` on the day. MRR and churn come with
  billing data (plan 10).
* Not computed yet: retention by acquisition channel (no channel in the schema), social metrics (plan 6).
"""
import datetime

from analytics.tracking import EVENTS_COLLECTION, SALTS_COLLECTION, actor_for
from util.time_util import utcnow

COLLECTION = "metrics_daily"
BACKFILL_DAYS = 32          # cohort day X's D30 is final once day X + 30 is over
RETENTION_DAYS = (1, 7, 30)
FUNNEL_DAYS = 7
FUNNEL = ("user_signed_up", "email_verified", "value_created", "goal_created", "action_created", "check_in_done")
DAY = datetime.timedelta(days=1)


def _start(day):
    return datetime.datetime(day.year, day.month, day.day)


def actor_links(db):
    """{actor: link key} for consenting users across the salts that still exist (in memory only)."""
    salts = sorted((s["_id"], s["secret"]) for s in db[SALTS_COLLECTION].find({}, {"secret": 1}))
    if len(salts) < 2:
        return {}
    links = {}
    for user in db.users.find({"analytics_consent": True}, {"_id": 1}):
        actors = [actor_for(user["_id"], secret) for _, secret in salts]
        for actor in actors:
            links[actor] = actors[-1]
    return links


def load_events(db, start, end):
    """Events with ts in [start, end), minimal fields."""
    return list(db[EVENTS_COLLECTION].find({"ts": {"$gte": start, "$lt": end}},
                                          {"name": 1, "actor": 1, "ts": 1, "props": 1, "_id": 0}))


class _Index:
    """Events grouped for fast windows: per user key, and per day."""

    def __init__(self, events, links):
        self.events = events
        self.by_user = {}
        for e in events:
            actor = e.get("actor")
            if actor and actor.startswith("u:"):
                key = links.get(actor, actor)
                e["_user"] = key
                self.by_user.setdefault(key, []).append(e)
            else:
                e["_user"] = None

    def window(self, start, end):
        return [e for e in self.events if start <= e["ts"] < end]

    @staticmethod
    def users(events, name=None, status=None):
        return {e["_user"] for e in events if e["_user"] and (name is None or e["name"] == name)
                and (status is None or (e.get("props") or {}).get("status") == status)}


def _ratio(a, b):
    return round(a / b, 4) if b else None


def _step(e):
    if e["name"] == "check_in_recorded":
        return "check_in_done" if (e.get("props") or {}).get("status") == "done" else None
    return e["name"]


def _surveys(events):
    nps = [e["props"]["score"] for e in events if e["name"] == "survey_answered" and e["props"].get("survey") == "nps"]
    csat = [e["props"]["score"] for e in events if e["name"] == "survey_answered" and e["props"].get("survey") == "csat"]
    promoters, detractors = sum(1 for s in nps if s >= 9), sum(1 for s in nps if s <= 6)
    return {
        "nps": {"responses": len(nps), "promoters": promoters, "passives": len(nps) - promoters - detractors,
                "detractors": detractors,
                "score": round(100 * (promoters - detractors) / len(nps), 1) if nps else None},
        "csat": {"responses": len(csat), "mean": round(sum(csat) / len(csat), 2) if csat else None},
        "dismissed": sum(1 for e in events if e["name"] == "survey_dismissed"),
    }


AI_USE_CASES = ("goal_sharpening", "custom_value_ideas", "report_explanation", "weekly_summary", "reschedule", "slip_risk",
                "reflection_prompt")
AI_ACCEPTABLE = ("goal_sharpening", "custom_value_ideas", "reschedule", "slip_risk", "reflection_prompt")   # the others are read, not accepted
AI_EVENTS = {"ai_draft_shown": "shown", "ai_draft_accepted": "accepted", "ai_draft_dismissed": "dismissed"}


def _ai(events):
    by = {uc: {"shown": 0, "accepted": 0, "dismissed": 0, "up": 0, "down": 0} for uc in AI_USE_CASES}
    for e in events:
        props = e.get("props") or {}
        row = by.get(props.get("use_case"))
        if row is None:
            continue
        if e["name"] in AI_EVENTS:
            row[AI_EVENTS[e["name"]]] += 1
        elif e["name"] == "ai_draft_rated" and props.get("rating") in ("up", "down"):
            row[props["rating"]] += 1
    for uc, row in by.items():
        row["acceptance_rate"] = _ratio(row["accepted"], row["shown"]) if uc in AI_ACCEPTABLE else None
    total = {k: sum(row[k] for row in by.values()) for k in ("shown", "accepted", "dismissed", "up", "down")}
    return {"shown_7d": total["shown"], "accepted_7d": total["accepted"], "dismissed_7d": total["dismissed"],
            "rated_up_7d": total["up"], "rated_down_7d": total["down"],
            "acceptance_rate_7d": _ratio(sum(by[uc]["accepted"] for uc in AI_ACCEPTABLE),
                                         sum(by[uc]["shown"] for uc in AI_ACCEPTABLE)),
            "helpful_rate_7d": _ratio(total["up"], total["up"] + total["down"]),
            "by_use_case": by}


def compute_day(index, day, now):
    """The metrics document for `day` (a date) from an _Index covering day − 29 … day + 31."""
    start = _start(day)
    end = start + DAY
    today = index.window(start, end)
    week = index.window(end - 7 * DAY, end)
    month = index.window(end - 30 * DAY, end)

    counts = {}
    for e in today:
        counts[e["name"]] = counts.get(e["name"], 0) + 1
    signups_by_method = {}
    for e in today:
        if e["name"] == "user_signed_up":
            method = (e.get("props") or {}).get("method", "unknown")
            signups_by_method[method] = signups_by_method.get(method, 0) + 1

    wau = len(index.users(week))
    week_check_ins = [e for e in week if e["name"] == "check_in_recorded"]
    done = sum(1 for e in week_check_ins if (e.get("props") or {}).get("status") == "done")

    cohort_signups = {}
    for e in today:
        if e["name"] == "user_signed_up" and e["_user"]:
            cohort_signups.setdefault(e["_user"], e["ts"])
    activated = 0
    retained = {f"d{n}": (0 if now >= start + (n + 1) * DAY else None) for n in RETENTION_DAYS}
    funnel_final = now >= end + FUNNEL_DAYS * DAY
    funnel = {step: 0 for step in FUNNEL} if funnel_final else None
    for user, signed_up_at in cohort_signups.items():
        mine = index.by_user.get(user, [])
        first_day = [e for e in mine if signed_up_at <= e["ts"] < signed_up_at + DAY]
        n = {name: sum(1 for e in first_day if e["name"] == name)
             for name in ("value_created", "goal_created", "action_created")}
        if n["value_created"] >= 3 and n["goal_created"] >= 1 and n["action_created"] >= 1:
            activated += 1
        for days in RETENTION_DAYS:
            key = f"d{days}"
            if retained[key] is not None:
                lo = start + days * DAY
                if any(lo <= e["ts"] < lo + DAY for e in mine):
                    retained[key] += 1
        if funnel is not None:
            reached = {_step(e) for e in mine if signed_up_at <= e["ts"] < signed_up_at + FUNNEL_DAYS * DAY}
            for step in FUNNEL:
                if step in reached:
                    funnel[step] += 1

    size = len(cohort_signups)
    surveys = _surveys(today)
    return {
        "_id": day.isoformat(),
        "date": start,
        "complete": now >= end,
        "events": dict(sorted(counts.items())),
        "signups": counts.get("user_signed_up", 0),
        "signups_by_method": dict(sorted(signups_by_method.items())),
        "north_star": {"follow_through_users_7d": len(index.users(week, "check_in_recorded", "done"))},
        "active": {"dau": len(index.users(today)), "wau": wau, "mau": len(index.users(month))},
        "engagement": {"check_ins_7d": len(week_check_ins), "check_ins_per_wau": _ratio(len(week_check_ins), wau),
                       "report_views_7d": sum(1 for e in week if e["name"] == "report_viewed")},
        "outcome": {"follow_through_rate_7d": _ratio(done, len(week_check_ins)),
                    "goals_achieved": counts.get("goal_achieved", 0)},
        "cohort": {"size": size, "activated_24h": activated, "activation_rate": _ratio(activated, size),
                   "retained": retained,
                   "retention_rate": {k: (_ratio(v, size) if v is not None else None) for k, v in retained.items()},
                   "funnel_7d": funnel},
        "surveys": surveys,
        "ai": _ai(week),
        "revenue": {"subscriptions_started": counts.get("subscription_started", 0),
                    "trials_started": sum(1 for e in today if e["name"] == "subscription_started"
                                          and (e.get("props") or {}).get("trial")),
                    "subscriptions_canceled": counts.get("subscription_canceled", 0)},
    }


def aggregate(db, first, last, now=None):
    """Recompute and upsert metrics for days first … last (dates, inclusive). Returns the number of days written."""
    now = now or utcnow()
    index = _Index(load_events(db, _start(first) - 30 * DAY, _start(last) + 32 * DAY), actor_links(db))
    day, written = first, 0
    while day <= last:
        doc = compute_day(index, day, now)
        doc["computed_at"] = now
        db[COLLECTION].replace_one({"_id": doc["_id"]}, doc, upsert=True)
        written += 1
        day += DAY
    return written


def aggregate_recent(db, now=None, days=BACKFILL_DAYS):
    """Nightly: yesterday and the `days` − 1 days before it."""
    now = now or utcnow()
    yesterday = now.date() - DAY
    return aggregate(db, yesterday - (days - 1) * DAY, yesterday, now)


def aggregate_today(db, now=None):
    now = now or utcnow()
    return aggregate(db, now.date(), now.date(), now)


# --- derived KPIs for Prometheus (OB-10 §2, OB-12): read existing fields, never stored --------------------------------
POOL_DAYS = 7               # cohort rates are pooled over this many cohort days (daily beta cohorts are under 5 people)


def stickiness(doc):
    """DAU / MAU of one metrics_daily document, None without MAU."""
    active = (doc or {}).get("active") or {}
    return _ratio(active.get("dau") or 0, active.get("mau") or 0)


def pooled_cohort(docs, path, days=POOL_DAYS):
    """(rate, pooled cohort size) over the `days` newest documents whose cohort field `path` is final (not None).

    `docs` are metrics_daily documents, newest first; `path` is a tuple into `cohort`, e.g. ("activated_24h",),
    ("retained", "d7") or ("funnel_7d", "goal_created"). Rate = Σ reached / Σ cohort size, None when the size is 0."""
    reached = size = used = 0
    for doc in docs:
        if used == days:
            break
        node = (doc or {}).get("cohort") or {}
        for key in path:
            node = node.get(key) if isinstance(node, dict) else None
        if node is None:
            continue
        reached += node
        size += (doc.get("cohort") or {}).get("size") or 0
        used += 1
    return _ratio(reached, size), size


def surveys_7d(docs, days=7):
    """NPS and CSAT over the answers of the `days` newest documents (newest first): {nps_score, nps_responses,
    csat_mean, csat_responses}. NPS = % promoters − % detractors; CSAT = mean of all answers."""
    promoters = detractors = nps = csat = 0
    csat_sum = 0.0
    for doc in list(docs)[:days]:
        surveys = (doc or {}).get("surveys") or {}
        n, c = surveys.get("nps") or {}, surveys.get("csat") or {}
        nps += n.get("responses") or 0
        promoters += n.get("promoters") or 0
        detractors += n.get("detractors") or 0
        if c.get("responses") and c.get("mean") is not None:
            csat += c["responses"]
            csat_sum += c["mean"] * c["responses"]
    return {"nps_score": round(100 * (promoters - detractors) / nps, 1) if nps else None, "nps_responses": nps,
            "csat_mean": round(csat_sum / csat, 2) if csat else None, "csat_responses": csat}
