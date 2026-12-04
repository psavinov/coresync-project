"""Match score and explanation (I-06.06, plans/06 §6.2). Pure functions: no database, no clock unless passed.

    score = w.values·cos(V_u, V_c) + w.goals·jaccard(G_u, G_c) + w.intents·intent_fit(N_u, N_c)
          + w.proximity·proximity + w.life_stage·[same life stage] + w.activity·activity(c)

Weights and constants live in `match_weights.json`, one entry per version; `score(..., version=None)` uses the
current one and reports `algo_version`, which match candidates store.

Inputs are `MatchProfile`s built by the matching job:

    values     {template_key: weight}       importance-weighted values vector (cosine ignores the scale)
    goals      set of goal template ids and "cat:<category>" for the categories of the user's goals
    intents    set of plans/05 INTENTS
    country, city_id, utc_offset_hours (at scoring time), life_stage
    days_inactive, streak_days             activity of the candidate

intent_fit: 1 when both want the same symmetric thing (accountability partner, discussion, local meetups) or one
is a mentor and the other a mentee; `intent_partial` (0.5) when both have intents but only a weaker fit (same role
twice, mentor/mentor or mentee/mentee, or one side "just browsing"); 0 when either has none.

The explanation lists the top contributors in order, as structured data the SPA words in the viewer's language
("Family, Health · both want an accountability partner").
"""
import json
import math
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

WEIGHTS_FILE = Path(__file__).with_name("match_weights.json")
SYMMETRIC_INTENTS = ("accountability_partner", "discussion", "local_meetups")
COMPLEMENTS = (("mentor", "mentee"),)
COMPONENTS = ("values", "goals", "intents", "proximity", "life_stage", "activity")


@dataclass
class MatchProfile:
    values: dict = field(default_factory=dict)
    goals: set = field(default_factory=set)
    intents: set = field(default_factory=set)
    country: str | None = None
    city_id: str | None = None
    utc_offset_hours: float | None = None
    life_stage: str | None = None
    days_inactive: float | None = None
    streak_days: int = 0


@lru_cache(maxsize=1)
def _config():
    return json.loads(WEIGHTS_FILE.read_text(encoding="utf-8"))


def current_version():
    return _config()["current"]


def params(version=None):
    config = _config()
    version = version or config["current"]
    if version not in config["versions"]:
        raise KeyError(f"unknown match weights version {version!r}")
    return version, config["versions"][version]


# --- components (each 0–1) ---------------------------------------------------------------------------------------------

def cosine(a, b):
    shared = set(a) & set(b)
    if not shared:
        return 0.0
    dot = sum(a[k] * b[k] for k in shared)
    norm = math.sqrt(sum(v * v for v in a.values())) * math.sqrt(sum(v * v for v in b.values()))
    return min(1.0, dot / norm) if norm else 0.0


def jaccard(a, b):
    union = set(a) | set(b)
    return len(set(a) & set(b)) / len(union) if union else 0.0


def intent_fit(a, b, partial=0.5):
    """(fit, the intent that gave it or None)."""
    a, b = set(a or ()), set(b or ())
    if not a or not b:
        return 0.0, None
    for intent in SYMMETRIC_INTENTS:
        if intent in a and intent in b:
            return 1.0, intent
    for x, y in COMPLEMENTS:
        if (x in a and y in b) or (y in a and x in b):
            return 1.0, f"{x}_{y}"
    return partial, None


def proximity(u, c, p):
    if u.city_id and u.city_id == c.city_id:
        return p["same_city"], "same_city"
    if u.country and u.country == c.country:
        return p["same_country"], "same_country"
    if u.utc_offset_hours is not None and c.utc_offset_hours is not None \
            and abs(u.utc_offset_hours - c.utc_offset_hours) <= p["near_timezone_hours"]:
        return p["near_timezone"], "near_timezone"
    return 0.0, None


def activity(c, p):
    if c.days_inactive is None:
        recency = 0.0
    elif c.days_inactive <= p["full_days"]:
        recency = 1.0
    else:
        recency = max(0.0, 1 - (c.days_inactive - p["full_days"]) / (p["zero_days"] - p["full_days"]))
    consistency = min(1.0, (c.streak_days or 0) / p["streak_full_days"])
    return p["recency_share"] * recency + (1 - p["recency_share"]) * consistency


# --- score -------------------------------------------------------------------------------------------------------------

def _components(u, c, p):
    fit, intent = intent_fit(u.intents, c.intents, p["intent_partial"])
    near, near_kind = proximity(u, c, p["proximity"])
    components = {
        "values": cosine(u.values, c.values),
        "goals": jaccard(u.goals, c.goals),
        "intents": fit,
        "proximity": near,
        "life_stage": 1.0 if u.life_stage and u.life_stage == c.life_stage else 0.0,
        "activity": activity(c, p["activity"]),
    }
    return components, intent, near_kind


def _total(contributions):
    return round(min(1.0, max(0.0, sum(contributions.values()))), 4)


def score_total(u, c, version=None):
    """Just `score(u, c)["score"]`: the matching job ranks ~2,000 candidates per user with this and builds the full
    result (shared, explanation) only for the rows it writes (I-06.25)."""
    _, p = params(version)
    w = p["weights"]
    parts = {"values": cosine(u.values, c.values), "goals": jaccard(u.goals, c.goals),
             "intents": intent_fit(u.intents, c.intents, p["intent_partial"])[0],
             "proximity": proximity(u, c, p["proximity"])[0],
             "life_stage": 1.0 if u.life_stage and u.life_stage == c.life_stage else 0.0,
             "activity": activity(c, p["activity"])}
    return _total({k: w[k] * parts[k] for k in COMPONENTS})


def score(u, c, version=None):
    """`{score, algo_version, components, contributions, shared, explanation, badge}` for viewer `u`, candidate `c`."""
    version, p = params(version)
    w = p["weights"]
    components, intent, near_kind = _components(u, c, p)
    contributions = {k: w[k] * components[k] for k in COMPONENTS}
    total = _total(contributions)

    shared_values = sorted(set(u.values) & set(c.values), key=lambda k: (-(u.values[k] * c.values[k]), k))
    shared_goal_categories = sorted(g[4:] for g in set(u.goals) & set(c.goals) if g.startswith("cat:"))
    shared = {"values": shared_values, "goal_categories": shared_goal_categories,
              "intents": sorted(set(u.intents) & set(c.intents))}
    return {
        "score": total,
        "algo_version": version,
        "components": {k: round(v, 4) for k, v in components.items()},
        "contributions": {k: round(v, 4) for k, v in contributions.items()},
        "shared": shared,
        "explanation": explain(contributions, shared, intent, near_kind, c.life_stage, p["explain"]),
        "badge": badge(total, p["badges"]),
    }


def explain(contributions, shared, intent, near_kind, life_stage, limits):
    """Top contributors first, only those that contributed; each part is data for the SPA to word."""
    parts = []
    for component in sorted(COMPONENTS, key=lambda k: -contributions[k]):
        if contributions[component] <= 0:
            continue
        if component == "values" and shared["values"]:
            parts.append({"kind": "values", "keys": shared["values"][:limits["max_values"]]})
        elif component == "goals" and shared["goal_categories"]:
            parts.append({"kind": "goal_categories", "keys": shared["goal_categories"][:limits["max_goal_categories"]]})
        elif component == "intents" and intent:
            parts.append({"kind": "intent", "key": intent})
        elif component == "proximity" and near_kind:
            parts.append({"kind": "proximity", "key": near_kind})
        elif component == "life_stage":
            parts.append({"kind": "life_stage", "key": life_stage})
    return parts


def badge(total, thresholds):
    if total >= thresholds["very_similar"]:
        return "very_similar"
    return "similar" if total >= thresholds["similar"] else "some_overlap"
