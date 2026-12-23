"""Context builder (I-16.01, plans/16 §16.2–16.3): the only data a provider ever sees.

Pseudonymised and minimal:

* entities get aliases (`V1`, `G3`, `A2`); real ids stay in `Context.refs` and are mapped back by the service;
* no profile data at all: no name, email, date of birth, gender, location, timezone, contacts or messages — the user
  document isn't read except to know which words to scrub;
* titles and summaries (the user's own planning text, needed for grounded answers) are scrubbed of e-mail
  addresses, URLs, phone numbers, @handles and the user's own name;
* dates become relative (`days_left`), check-ins become counts; skip reasons become theme counts (never note text).

Same data → same context (sorted, aliases by importance then id), which is what makes the 24 h cache work.
"""
import datetime as dt
import re
from dataclasses import dataclass, field

from ai import risk as slip_risk, themes, timing
from report import whatif
from report import engine, insights as report_insights, rhythm, store as report_store
from report.occurrences import _day, aggregate
from util import insight_dismissals
from util.archive import ACTIVE
from util.reminder_schedule import user_timezone

REDACTED = "[…]"
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+")
_URL = re.compile(r"(https?://|www\.)\S+", re.I)
_PHONE = re.compile(r"\+?\d[\d\s().-]{6,}\d")
_HANDLE = re.compile(r"(?<!\w)@\w{2,}")
TITLE_MAX = 120
WEEK, MONTH = 7, 28
# I-16.13+: coaching use cases also see when things get done (aggregates only) and 12 weeks of check-ins
TIMING_USE_CASES = frozenset({"reschedule", "weekly_summary", "slip_risk", "reflection_prompt"})
RISK_USE_CASES = frozenset({"slip_risk", "weekly_summary"})                     # I-16.14
REASON_USE_CASES = frozenset({"reflection_prompt", "weekly_summary"})          # I-16.15
# "not now" on a coaching draft (28 days)
DISMISS_CODES = {"reschedule": "AI_RESCHEDULE", "slip_risk": "AI_SLIP_RISK", "reflection_prompt": "AI_REFLECTION"}
HISTORY_DAYS = 7 * 12


@dataclass
class Context:
    data: dict
    refs: dict = field(default_factory=dict)        # alias → real id

    def ref_of(self, real_id):
        return next((alias for alias, rid in self.refs.items() if rid == str(real_id)), None)


def private_words(user):
    """Words of the user's name and e-mail local part (3+ letters): removed from titles."""
    parts = re.split(r"[\W_]+", f"{(user or {}).get('name') or ''} {((user or {}).get('email') or '').split('@')[0]}")
    return sorted({p.casefold() for p in parts if len(p) >= 3}, key=len, reverse=True)


def scrub(text, private=()):
    text = str(text or "")
    for pattern in (_EMAIL, _URL, _PHONE, _HANDLE):
        text = pattern.sub(REDACTED, text)
    for word in private:
        text = re.sub(rf"(?<!\w){re.escape(word)}(?!\w)", REDACTED, text, flags=re.I)
    return re.sub(r"\s+", " ", text).strip()[:TITLE_MAX]


def _number(goal, level, private):
    """A level that only has a number (I-04.33): "20 runs"."""
    measure = goal.get("measure") or {}
    return f"{measure[level]:g} {scrub(measure.get('unit'), private)}".strip() if measure.get(level) else None


def _aliases(values, goals, actions):
    by_weight = sorted(values, key=lambda v: (-(v.get("weight") or 0), str(v["_id"])))
    refs, alias = {}, {}
    for i, v in enumerate(by_weight, 1):
        alias[str(v["_id"])] = f"V{i}"
    value_rank = {str(v["_id"]): i for i, v in enumerate(by_weight)}
    for i, g in enumerate(sorted(goals, key=lambda g: (value_rank.get(str(g.get("value_id")), 999), str(g["_id"]))), 1):
        alias[str(g["_id"])] = f"G{i}"
    for i, a in enumerate(sorted(actions, key=lambda a: (alias.get(str(a.get("goal_id")), "G999"), str(a["_id"]))), 1):
        alias[str(a["_id"])] = f"A{i}"
    for real, a in alias.items():
        refs[a] = real
    return alias, refs


def _counts(agg, alias):
    def keyed(part):
        return {alias[str(k)]: v for k, v in sorted(agg[part].items(), key=lambda kv: str(kv[0])) if str(k) in alias}
    return {"total": agg["total"], "values": keyed("values"), "goals": keyed("goals"), "actions": keyed("actions")}


def _insight(insight, alias):
    params = dict(insight.get("params") or {})
    if isinstance(params.get("missing"), dict):
        params["missing"] = {alias[str(k)]: v for k, v in params["missing"].items() if str(k) in alias}
    return {"code": insight["code"], "severity": insight["severity"],
            "refs": [alias[str(e)] for e in insight.get("entity_ids") or [] if str(e) in alias], "params": params}


def _request(request, alias, private):
    """Use-case input: `<x>_id` values become `<x>_ref` aliases (unknown ids are dropped), text is scrubbed."""
    out = {}
    for key, value in sorted((request or {}).items()):
        if key.endswith("_id"):
            if str(value) in alias:
                out[key[:-3] + "_ref"] = alias[str(value)]
        elif isinstance(value, str):
            out[key] = scrub(value, private)
        else:
            out[key] = value
    return out


def build(db, user, today, use_case, language="en", request=None, catalogue=None):
    """Context for `use_case` on the user's local `today`. `request`: the use case's input (`value_id` etc. become
    aliases); `catalogue`: optional catalogue material (localised suggestion texts, no user data)."""
    user_id = user["_id"]
    private = private_words(user)
    coaching = use_case in TIMING_USE_CASES
    values, goals, actions, logs = report_store.load_inputs(db, user_id, today,
                                                            days=HISTORY_DAYS if coaching else None)
    titles = {str(d["_id"]): d.get("title") for d in db.goals.find({"user_id": user_id, **ACTIVE}, {"title": 1})}
    summaries = {str(d["_id"]): d.get("summary") for d in db.actions.find({"user_id": user_id, **ACTIVE}, {"summary": 1})}
    alias, refs = _aliases(values, goals, actions)

    metrics = engine.compute(values, goals, actions, logs, today)
    dismissed = insight_dismissals.active(db, user_id)
    found = report_insights.without_dismissed(report_insights.build(values, goals, actions, logs, today), dismissed)
    week = aggregate(actions, logs, today - dt.timedelta(days=WEEK - 1), today)
    month = aggregate(actions, logs, today - dt.timedelta(days=MONTH - 1), today)

    data = {
        "use_case": use_case,
        "language": language,
        "values": sorted(({
            "ref": alias[str(v["_id"])], "title": scrub(v.get("title"), private), "weight": v.get("weight", 0),
            "status": metrics["by_value"][v["_id"]]["status"],
            "importance_pct": round(100 * metrics["by_value"][v["_id"]]["importance"]),
            "effort_pct": round(100 * metrics["by_value"][v["_id"]]["effort"]),
            "planned_minutes_30d": round(metrics["by_value"][v["_id"]]["inputs"]["planned"]),
            "done_minutes_30d": round(metrics["by_value"][v["_id"]]["inputs"]["done"]),
            "goals": metrics["by_value"][v["_id"]]["inputs"]["goals"],
        } for v in values), key=lambda v: int(v["ref"][1:])),
        "goals": sorted(({
            "ref": alias[str(g["_id"])], "value_ref": alias.get(str(g.get("value_id"))),
            "title": scrub(titles.get(str(g["_id"])), private), "weight": g.get("weight", 0),
            "levels": {lvl: scrub(g.get(lvl), private) or _number(g, lvl, private) for lvl in ("min", "mid", "max")},
            "achieved": bool(g.get("achieved")),
            "days_left": (_day(g["deadline"]) - today).days if g.get("deadline") else None,
        } for g in goals), key=lambda g: int(g["ref"][1:])),
        "actions": sorted(({
            "ref": alias[str(a["_id"])], "goal_ref": alias.get(str(a.get("goal_id"))),
            "value_ref": alias.get(str(a.get("value_id"))), "summary": scrub(summaries.get(str(a["_id"])), private),
            "repeat": a.get("repeat_rule") or a.get("repeat"),
        } for a in actions), key=lambda a: int(a["ref"][1:])),
        "stats": {"week": _counts(week, alias), "month": _counts(month, alias)},
        "alignment": metrics["alignment"],
        "follow_through": metrics["follow_through"],
        "insights": [_insight(i, alias) for i in found["problems"]],
        "wins": [_insight(i, alias) for i in found["wins"]],
        "request": _request(request, alias, private),
        "catalogue": catalogue or {},
    }
    if coaching:
        data["timing"] = _timing(actions, logs, alias, user, today, dismissed, DISMISS_CODES.get(use_case))
    if use_case in RISK_USE_CASES:
        data["risk"] = _risk(db, values, goals, actions, logs, alias, today, dismissed, DISMISS_CODES.get(use_case))
    if use_case in REASON_USE_CASES:
        data["reasons"] = _reasons(db, user_id, actions, logs, alias, today, dismissed, DISMISS_CODES.get(use_case))
    return Context(data=data, refs=refs)


def _reasons(db, user_id, actions, logs, alias, today, dismissed, code):
    """I-16.15: actions skipped or missed ≥ 2 times in 14 days with one dominant reason (chips, else themes inferred
    from notes): the theme, its count of the reasons, the slips and whether a reminder is on. Counts only."""
    found = themes.counts(actions, logs, today)
    notify = {str(d["_id"]): bool(d.get("notify")) for d in
              db.actions.find({"user_id": user_id, "_id": {"$in": list(found)}}, {"notify": 1})} if found else {}
    out = {}
    for aid, entry in found.items():
        theme = themes.dominant(entry)
        if theme is None or aid not in alias or (code and (code, aid) in dismissed):
            continue
        out[alias[aid]] = {"theme": theme, "count": entry["themes"][theme], "reasons": sum(entry["themes"].values()),
                           "skipped": entry["skipped"], "missed": entry["missed"], "reminder": notify.get(aid, False)}
    return dict(sorted(out.items(), key=lambda kv: int(kv[0][1:])))


def _risk(db, values, goals, actions, logs, alias, today, dismissed, code):
    """I-16.14: at-risk actions (riskiest first) with the chance of doing the next occurrence, the last 8 weeks' counts,
    when it's next due (days from today, weekday) and the alignment score if it were paused (what-if, RP-04)."""
    found = [r for r in slip_risk.at_risk(actions, logs, today, slip_risk.load_priors(db))
             if str(r["action_id"]) in alias and not (code and (code, str(r["action_id"])) in dismissed)]
    found = found[:slip_risk.MAX_SHOWN]
    base = whatif.Base(values, goals, actions, logs, today) if found else None
    out = {}
    for r in found:
        paused = base.simulate([{"type": "pause_action", "action_id": r["action_id"]}])["alignment"]
        out[alias[str(r["action_id"])]] = {
            "chance_pct": round(100 * r["p"]), "done": r["done"], "expected": r["expected"],
            "in_days": (r["next"] - today).days, "weekday": r["next"].weekday(),
            "alignment": base.current["alignment"], "alignment_if_paused": paused}
    return out


def _timing(actions, logs, alias, user, today, dismissed, code):
    """I-16.13: per action alias, a clearly better time of day (`times`) or weekday (`weekdays`) from the user's own
    check-ins. Aggregates only (planned / usual / suggested time, counts, rates); actions the user said "not now" to
    for this use case are left out."""
    tz = user_timezone(user)
    pattern = rhythm.build(actions, logs, today)
    times, weekdays = {}, {}
    for action in actions:
        ref = alias.get(str(action["_id"]))
        if ref is None or (code and (code, str(action["_id"])) in dismissed):
            continue
        best = timing.best_time(action, logs, tz, today)
        if best:
            times[ref] = {"planned": best["from"], "usual": best["median"], "to": best["to"], "done": best["done"]}
        hint = timing.weekday_hint(action, pattern)
        if hint:
            weekdays[ref] = hint
    return {"times": dict(sorted(times.items())), "weekdays": dict(sorted(weekdays.items()))}
