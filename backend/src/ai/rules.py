"""In-house rule/template engine (I-16.02, plans/16 §16.3 back-end 1): the default provider, no model.

Deterministic: the output depends only on the context and the template strings, so the same input always gives
the same output (and evals are exact). Covers use cases 1, 3 and 4 at a basic level:

* `goal_sharpening` — the closest catalogue goal (word overlap with the draft title, I-03.08 stemming) lends its
  min/mid/max levels and starter actions; with no match, generic weekly-frequency levels and two starter actions.
* `weekly_summary` — went well: an achieved goal, else the value with most check-ins done this week; slipped: the
  action with most missed occurrences; suggestion: reschedule that action, else the top report insight, else
  "keep going" (or "plan something" for an empty week).
* `report_explanation` — a sentence per status with the value's importance and effort shares, plus facts: weight,
  the last 4 weeks' check-ins, goal count and the most important insight touching the value or its goals.
"""
from ai.adapter import Provider, ProviderUnavailable, register
from suggestions.personal import _overlap, words

SHORT = 60          # titles quoted inside 120-character fields are cut to this many characters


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
        wanted = words(draft)
        catalogue = context.get("catalogue") or {}
        best, best_score = None, 0
        for goal in catalogue.get("goals") or []:
            score = _overlap(wanted, words(goal.get("title"))) * 2 + _overlap(
                wanted, words(" ".join(filter(None, (goal.get(k) for k in ("min", "mid", "max"))))))
            if score > best_score:
                best, best_score = goal, score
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
        if worst:
            ref, counts = worst
            name = _short(actions[ref]["summary"])
            slipped = _fmt(s["slipped_action"], action=name, missed=missed(counts), expected=counts["expected"])
            suggestion = _fmt(s["suggest_reschedule"], action=name)
            mentioned.append(actions[ref]["value_ref"])
        else:
            slipped = None
            code = next((i["code"] for i in context.get("insights") or [] if f"suggest_{i['code']}" in s), None)
            suggestion = s[f"suggest_{code}"] if code else s["suggest_keep_going"]
        refs = [r for i, r in enumerate(mentioned) if r and r not in mentioned[:i]]
        return {"went_well": went_well, "slipped": slipped, "suggestion": suggestion, "value_refs": refs}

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
