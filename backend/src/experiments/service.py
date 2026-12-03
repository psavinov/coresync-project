"""Experiments (I-14.10, plans/14 §14.3): variants through variant flags, exposures as analytics events, analysis.

    from experiments import expose
    arm = expose("onboarding_layout_test", g.current_user)   # "a" / "b" / None (not in the experiment)

`expose` logs `experiment_exposed {experiment, variant}` (events.json) for users in the audience while the
experiment runs; the SPA reports exposures through `POST /api/v1/me/experiments/<key>/exposure`.

Results (`results(db, key)`) count **users**, through the pseudonymous analytics actor: an exposed user is one with an
`experiment_exposed` event in the experiment window, assigned to the arm of their first exposure (users seen in more
than one arm, e.g. after a variant weight change, are excluded and counted); a conversion is a primary-metric event
by the same actor at or after their first exposure, inside the window. Actors are linked across salt rotations
(`analytics.metrics.actor_links`). Users without analytics consent have no actor and aren't counted: results describe
consenting users only.
"""
import logging

from analytics import track
from analytics.metrics import actor_links
from analytics.tracking import EVENTS_COLLECTION
from experiments.stats import analyse, sample_size
from flags import service as flags
from util.time_util import utcnow

log = logging.getLogger(__name__)
COLLECTION = "experiments"
EXPOSURE = "experiment_exposed"


def _db():
    from db.connection import get_db
    return get_db()


def expose(key, user, db=None):
    """The user's arm in a running experiment (and an exposure event), or None."""
    db = db if db is not None else _db()
    exp = db[COLLECTION].find_one({"_id": key, "status": "running"}, {"flag": 1})
    if exp is None or not user:
        return None
    arm = flags.assignment(exp["flag"], user, db)
    if arm is not None:
        track(EXPOSURE, {"experiment": key, "variant": arm}, user_id=user["_id"], locale=user.get("language"))
    return arm


def arms_of(flag_doc):
    return [v["key"] for v in (flag_doc or {}).get("variants") or [] if v.get("weight", 0) > 0]


def min_sample(exp, flag_doc):
    comparisons = max(1, len(arms_of(flag_doc)) - 1)
    return sample_size(exp["baseline"], exp["mde"], exp["alpha"], exp["power"], comparisons)


def results(db, exp, now=None):
    end = exp.get("stopped_at") or now or utcnow()
    start = exp.get("started_at")
    flag_doc = db.flags.find_one({"_id": exp["flag"]}) or {}
    arms = {arm: [0, 0] for arm in arms_of(flag_doc)}
    arms.setdefault(exp["control"], [0, 0])
    if start is None:
        return {**analyse({k: tuple(v) for k, v in arms.items()}, exp["control"], exp["alpha"],
                          exp.get("min_sample_per_arm") or 0), "excluded_users": 0, "window": [None, None]}
    links = actor_links(db)
    window = {"$gte": start, "$lte": end}
    first = {}                       # user key → (ts, arm)
    seen = {}                        # user key → arms
    for e in db[EVENTS_COLLECTION].find({"name": EXPOSURE, "props.experiment": exp["_id"], "ts": window,
                                         "actor": {"$ne": None}}, {"actor": 1, "ts": 1, "props": 1}):
        user = links.get(e["actor"], e["actor"])
        arm = (e.get("props") or {}).get("variant")
        seen.setdefault(user, set()).add(arm)
        if user not in first or e["ts"] < first[user][0]:
            first[user] = (e["ts"], arm)
    excluded = {u for u, a in seen.items() if len(a) > 1}
    converted = set()
    for e in db[EVENTS_COLLECTION].find({"name": exp["metric"], "ts": window, "actor": {"$ne": None}},
                                        {"actor": 1, "ts": 1}):
        user = links.get(e["actor"], e["actor"])
        if user in first and user not in excluded and e["ts"] >= first[user][0]:
            converted.add(user)
    for user, (_, arm) in first.items():
        if user in excluded:
            continue
        arms.setdefault(arm, [0, 0])
        arms[arm][1] += 1
        arms[arm][0] += user in converted
    out = analyse({k: tuple(v) for k, v in arms.items()}, exp["control"], exp["alpha"],
                  exp.get("min_sample_per_arm") or 0)
    return {**out, "excluded_users": len(excluded), "window": [start, end]}
