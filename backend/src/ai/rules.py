"""In-house rule/template engine (I-16.02, plans/16 §16.3 back-end 1): the default provider, no model.

Deterministic: the output depends only on the context and the template strings, so the same input always gives
the same output (and evals are exact). Covers use cases 1–4 at a basic level:

* `goal_sharpening` — the closest catalogue goal (word overlap with the draft title, I-03.08 stemming; blended with
  the meaning similarity in `catalogue.similarity` when the API could encode, I-16.12) lends its min/mid/max levels
  and starter actions; with no match, generic weekly-frequency levels and two starter actions.
* `custom_value_ideas` — first up to two goals of the value's nearest catalogue templates by meaning
  (`catalogue.nearby`, I-16.12), then value-specific ideas (regular time, learning, sharing, a first milestone) with
  levels and a starter action; the user's own goals and the catalogue ideas already shown (`catalogue.goals`) are skipped;
  always 3–4 drafts (I-16.07).
* `weekly_summary` — went well: an achieved goal, else the value with most check-ins done this week; slipped: the
  action with most missed occurrences; suggestion: reschedule that action (to the time its check-ins cluster around when `timing` has one, I-16.13), else the top report insight, else
  "keep going" (or "plan something" for an empty week).
* `reschedule` (I-16.13) — up to two drafts from `timing`: a clearly better time of day (most evidence first), then
  a weekday hint for a weekly action planned on the user's weakest weekday.
* `slip_risk` (I-16.14) — the at-risk actions of `risk` with one remedy each: a better time, pausing (when the
  what-if score is higher) or a smaller version this week.
* `reflection_prompt` (I-16.15) — one question about the first action of `reasons` (skipped or missed ≥ 2 times in
  two weeks with one dominant reason) with the remedy for its theme: a better time / the goal (time), the goal
  (energy, plans changed), a reminder (forgot), the value it serves (motivation). The weekly summary asks the same
  question about the slipped action.
* `report_explanation` — a sentence per status with the value's importance and effort shares, plus facts: weight,
  the last 4 weeks' check-ins, goal count and the most important insight touching the value or its goals.
"""
from ai.adapter import Provider, ProviderUnavailable, register
from suggestions.personal import _overlap, words

SHORT = 60          # titles quoted inside 120-character fields are cut to this many characters
# I-16.12: goal sharpening blends meaning (cosine of the draft and the catalogue goal title) with word overlap
# (normalised by the best candidate's). Below MIN_BLEND nothing is close enough: the generic draft.
# Tuned on ai/evals/sharpening_set.py (python -m ai.evals.sharpening).
SEMANTIC_WEIGHT = 0.8
MIN_BLEND = 0.45


def _overlap_score(wanted, goal):
    return _overlap(wanted, words(goal.get("title"))) * 2 + _overlap(
        wanted, words(" ".join(filter(None, (goal.get(k) for k in ("min", "mid", "max"))))))


def pick_catalogue_goal(draft, goals, similarity=None, weight=SEMANTIC_WEIGHT, floor=MIN_BLEND):
    """The catalogue goal closest to a draft title, or None. Words only (the first best overlap > 0) unless
    `similarity` ({goal id: cosine}) is given; then α·cosine + (1-α)·overlap/best overlap, at least `floor`."""
    wanted = words(draft)
    scored = [(_overlap_score(wanted, goal), goal) for goal in goals]
    if not similarity:
        best, best_score = None, 0
        for score, goal in scored:
            if score > best_score:
                best, best_score = goal, score
        return best
    top = max((score for score, _ in scored), default=0) or 1
    blended = [(weight * similarity.get(goal["id"], 0.0) + (1 - weight) * score / top, -i, goal)
               for i, (score, goal) in enumerate(scored)]
    best = max(blended, key=lambda b: b[:2], default=None)
    return best[2] if best and best[0] >= floor else None


def _short(text, limit=SHORT):
    text = " ".join(str(text or "").split())
    if len(text) <= limit:
        return text
    cut = text[:limit].rsplit(" ", 1)[0] if " " in text[:limit] else text[:limit]
    return cut.rstrip(",.;:-") + "…"


def _fmt(text, **params):
    return text.format(**params)


def _by_ref(items):
    return {item["ref"]: item for item in items}


@register
class RulesProvider(Provider):
    name = "rules"

    def generate(self, request):
        strings = request.template.strings(request.language)
        handler = getattr(self, f"_{request.use_case}", None)
        if handler is None:
            raise ProviderUnavailable(f"rules: no engine for {request.use_case}")
        return handler(request.context, strings)

    # use case 1 ---------------------------------------------------------------------------------------------
    @staticmethod
    def _goal_sharpening(context, s):
        draft = context["request"].get("title") or ""
        if not draft.strip():
            raise ProviderUnavailable("rules: goal_sharpening needs request.title")
        title = _short(draft, 120)
        catalogue = context.get("catalogue") or {}
        best = pick_catalogue_goal(draft, catalogue.get("goals") or [], catalogue.get("similarity"))
        if best and all(best.get(k) for k in ("min", "mid", "max")):
            actions = (catalogue.get("actions") or {}).get(best["id"]) or []
            return {"title": title,
                    "levels": {k: _short(best[k], 120) for k in ("min", "mid", "max")},
                    "actions": [{"summary": _short(a["summary"], 120), "target_level": a["target_level"]}
                                for a in actions[:3]],
                    "note": _fmt(s["note_catalogue"], template=_short(best["title"]))}
        short = _short(draft)
        return {"title": title,
                "levels": {k: _fmt(v, title=short) for k, v in s["levels_generic"].items()},
                "actions": [{"summary": _fmt(a["summary"], title=short), "target_level": a["target_level"]}
                            for a in s["actions_generic"]],
                "note": s["note_generic"]}

    # use case 3 ---------------------------------------------------------------------------------------------
    @staticmethod
    def _weekly_summary(context, s):
        week = context["stats"]["week"]
        values, goals, actions = _by_ref(context["values"]), _by_ref(context["goals"]), _by_ref(context["actions"])
        mentioned = []

        win = next((ref for w in context.get("wins") or [] for ref in w["refs"] if ref in goals), None)
        best = max(((ref, c) for ref, c in week["values"].items() if ref in values and c["done"] > 0),
                   key=lambda rc: (rc[1]["done"], -int(rc[0][1:])), default=None)
        if week["total"]["expected"] == 0 and not win:
            top = context["values"][0]["ref"] if context["values"] else None
            return {"went_well": s["nothing_planned"], "slipped": None,
                    "suggestion": _fmt(s["suggest_plan"], value=_short(values[top]["title"])) if top
                    else s["suggest_VALUES_WITHOUT_GOALS"],
                    "value_refs": [top] if top else []}
        if win:
            went_well = _fmt(s["went_well_win"], goal=_short(goals[win]["title"]))
            mentioned.append(goals[win]["value_ref"])
        elif best:
            ref, counts = best
            went_well = _fmt(s["went_well_value"], value=_short(values[ref]["title"]), done=counts["done"],
                             expected=counts["expected"])
            mentioned.append(ref)
        else:
            went_well = s["went_well_none"]

        def missed(counts):
            return counts["expected"] - counts["done"] - counts["skipped"]
        worst = max(((ref, c) for ref, c in week["actions"].items() if ref in actions and missed(c) > 0),
                    key=lambda rc: (missed(rc[1]), -int(rc[0][1:])), default=None)
        reasons = context.get("reasons") or {}

        def reflection(ref):                                                # template v2, I-16.15
            reason = reasons.get(ref)
            if not reason or f"reflect_{reason['theme']}" not in s:
                return None
            key = "forgot_reminded" if reason["theme"] == "forgot" and reason.get("reminder") else reason["theme"]
            value = values.get(actions[ref]["value_ref"]) or {}
            return _fmt(s[f"reflect_{key}"], action=_short(actions[ref]["summary"]), value=_short(value.get("title")))

        if worst:
            ref, counts = worst
            name = _short(actions[ref]["summary"])
            slipped = _fmt(s["slipped_action"], action=name, missed=missed(counts), expected=counts["expected"])
            better = ((context.get("timing") or {}).get("times") or {}).get(ref)
            if reflection(ref):
                suggestion = reflection(ref)
            elif better and "suggest_reschedule_time" in s:                 # template v2, I-16.13
                suggestion = _fmt(s["suggest_reschedule_time"], action=name, usual=better["usual"], to=better["to"])
            else:
                suggestion = _fmt(s["suggest_reschedule"], action=name)
            mentioned.append(actions[ref]["value_ref"])
        else:
            slipped = None
            code = next((i["code"] for i in context.get("insights") or [] if f"suggest_{i['code']}" in s), None)
            suggestion = s[f"suggest_{code}"] if code else s["suggest_keep_going"]
            risky = next(((ref, r) for ref, r in sorted((context.get("risk") or {}).items(),
                                                         key=lambda rr: (rr[1]["chance_pct"], int(rr[0][1:])))
                          if ref in actions), None)
            if risky and "suggest_at_risk" in s:                                   # template v2, I-16.14
                ref, r = risky
                suggestion = _fmt(s["suggest_at_risk"], action=_short(actions[ref]["summary"]), done=r["done"],
                                  expected=r["expected"])
                mentioned.append(actions[ref]["value_ref"])
            else:
                asked = next((ref for ref in sorted(reasons, key=lambda r: int(r[1:])) if ref in actions and reflection(ref)),
                             None)
                if asked:
                    suggestion = reflection(asked)
                    mentioned.append(actions[asked]["value_ref"])
        refs = [r for i, r in enumerate(mentioned) if r and r not in mentioned[:i]]
        return {"went_well": went_well, "slipped": slipped, "suggestion": suggestion, "value_refs": refs}

    # use case 2 ---------------------------------------------------------------------------------------------
    IDEAS = ("routine", "learn", "share", "milestone")
    MAX_IDEAS = 5

    @classmethod
    def _custom_value_ideas(cls, context, s):
        ref = context["request"].get("value_ref")
        value = _by_ref(context["values"]).get(ref)
        if not value or not value.get("title"):
            raise ProviderUnavailable("rules: custom_value_ideas needs a known request.value_ref")
        name = _short(value["title"], 40)
        shown = (context.get("catalogue") or {}).get("goals") or []
        taken = {" ".join(str(g.get("title") or "").casefold().split()) for g in [*context["goals"], *shown]}
        drafts = []

        def add(draft):
            key = " ".join(draft["title"].casefold().split())
            if key not in taken and len(drafts) < cls.MAX_IDEAS:
                taken.add(key)
                drafts.append(draft)

        for goal in (context.get("catalogue") or {}).get("nearby") or []:          # I-16.12: nearest templates
            add({"title": _short(goal["title"], 120), "levels": {lvl: _short(goal[lvl], 120) for lvl in ("min", "mid", "max")},
                 "actions": [{"summary": _short(goal.get("action") or _fmt(s["routine_action"], value=name), 120),
                              "target_level": "min"}]})
        for idea in cls.IDEAS:
            add({"title": _short(_fmt(s[f"{idea}_title"], value=name), 120),
                 "levels": {lvl: s[f"{idea}_{lvl}"] for lvl in ("min", "mid", "max")},
                 "actions": [{"summary": _short(_fmt(s[f"{idea}_action"], value=name), 120), "target_level": "min"}]})
        return {"value_ref": ref, "goals": drafts}

    # I-16.13 ------------------------------------------------------------------------------------------------
    MAX_RESCHEDULE = 2

    @classmethod
    def _reschedule(cls, context, s):
        """Better times first (most evidence first), then weekday hints, at most two drafts, one per action."""
        actions = _by_ref(context["actions"])
        timing = context.get("timing") or {}
        items, used = [], set()
        times = sorted(((ref, t) for ref, t in (timing.get("times") or {}).items() if ref in actions),
                       key=lambda rt: (-rt[1]["done"], int(rt[0][1:])))
        for ref, t in times:
            if len(items) < cls.MAX_RESCHEDULE:
                items.append({"action_ref": ref, "kind": "time", "to_time": t["to"], "to_weekday": None,
                              "text": _fmt(s["time"], action=_short(actions[ref]["summary"]), usual=t["usual"],
                                           planned=t["planned"], to=t["to"])})
                used.add(ref)
        for ref, w in sorted((timing.get("weekdays") or {}).items(), key=lambda rw: int(rw[0][1:])):
            if ref in actions and ref not in used and len(items) < cls.MAX_RESCHEDULE:
                items.append({"action_ref": ref, "kind": "weekday", "to_time": None, "to_weekday": w["to"],
                              "text": _fmt(s["weekday"], action=_short(actions[ref]["summary"]),
                                           day=s[f"weekday_{w['from']}"], best=s[f"weekday_{w['to']}"],
                                           rate=w["from_rate"], best_rate=w["to_rate"])})
        return {"items": items}

    # I-16.14 ------------------------------------------------------------------------------------------------
    @staticmethod
    def _slip_risk(context, s):
        """One item per at-risk action (riskiest first): when it's due, its last 8 weeks, one remedy: a better time
        (I-16.13) if known, else pausing it when that raises the score, else a smaller version this week."""
        actions = _by_ref(context["actions"])
        times = (context.get("timing") or {}).get("times") or {}
        risk = context.get("risk") or {}
        items = []
        for ref, r in sorted(risk.items(), key=lambda rr: (rr[1]["chance_pct"], int(rr[0][1:]))):
            if ref not in actions:
                continue
            when = s["when_today"] if r["in_days"] == 0 else (s["when_tomorrow"] if r["in_days"] == 1
                                                               else s[f"when_{r['weekday']}"])
            lead = _fmt(s["risk"], action=_short(actions[ref]["summary"]), when=when, done=r["done"],
                        expected=r["expected"])
            now, paused = r.get("alignment"), r.get("alignment_if_paused")
            if ref in times:
                item = {"remedy": "time", "to_time": times[ref]["to"],
                        "text": f"{lead} {_fmt(s['remedy_time'], to=times[ref]['to'])}"}
            elif now is not None and paused is not None and paused > now:
                item = {"remedy": "pause", "to_time": None,
                        "text": f"{lead} {_fmt(s['remedy_pause'], now=now, after=paused)}"}
            else:
                item = {"remedy": "smaller", "to_time": None, "text": f"{lead} {s['remedy_smaller']}"}
            items.append({"action_ref": ref, "chance_pct": r["chance_pct"], **item})
        return {"items": items[:2]}

    @staticmethod
    def _reflection_prompt(context, s):
        """I-16.15: one question about the first action in `reasons`, with the remedy for its theme."""
        actions = _by_ref(context["actions"])
        values = _by_ref(context["values"])
        times = (context.get("timing") or {}).get("times") or {}
        for ref, reason in sorted((context.get("reasons") or {}).items(), key=lambda rr: int(rr[0][1:])):
            if ref not in actions:
                continue
            action, theme = actions[ref], reason["theme"]
            name = _short(action["summary"])
            item = {"action_ref": ref, "theme": theme, "to_time": None, "value_ref": None}
            if theme == "time" and ref in times:
                item.update(remedy="time", to_time=times[ref]["to"], text=_fmt(s["q_time_move"], action=name,
                                                                               to=times[ref]["to"]))
            elif theme == "forgot":
                item.update(remedy="reminder",
                            text=_fmt(s["q_forgot_reminded" if reason.get("reminder") else "q_forgot"], action=name))
            elif theme == "motivation" and action.get("value_ref") in values:
                item.update(remedy="value", value_ref=action["value_ref"],
                            text=_fmt(s["q_motivation"], action=name, value=_short(values[action["value_ref"]]["title"])))
            elif theme in ("time", "energy", "plans_changed"):
                item.update(remedy="goal", text=_fmt(s[f"q_{theme}"], action=name))
            else:
                continue
            return {"items": [item]}
        return {"items": []}

    # use case 4 ---------------------------------------------------------------------------------------------
    @staticmethod
    def _report_explanation(context, s):
        ref = context["request"].get("value_ref")
        value = _by_ref(context["values"]).get(ref)
        if not value:
            raise ProviderUnavailable("rules: report_explanation needs a known request.value_ref")
        name = _short(value["title"])
        text = _fmt(s[f"status_{value['status']}"], value=name, importance=value["importance_pct"],
                    effort=value["effort_pct"])
        facts = [_fmt(s["fact_importance"], weight=value["weight"], importance=value["importance_pct"])]
        month = context["stats"]["month"]["values"].get(ref)
        facts.append(_fmt(s["fact_checkins"], done=month["done"], expected=month["expected"])
                     if month and month["expected"] else s["fact_no_checkins"])
        facts.append(_fmt(s["fact_goals"], goals=value["goals"]))
        own_goals = {g["ref"] for g in context["goals"] if g["value_ref"] == ref}
        insight = next((i for i in context.get("insights") or []
                        if f"insight_{i['code']}" in s and ({ref} | own_goals) & set(i["refs"])), None)
        if insight:
            facts.append(s[f"insight_{insight['code']}"])
        return {"value_ref": ref, "status": value["status"], "text": text, "facts": facts}
