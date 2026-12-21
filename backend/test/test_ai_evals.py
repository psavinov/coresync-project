"""Offline eval set and runner (I-16.10): the set is deterministic and covers 3 languages, the rubric catches bad
answers, and the in-house engine stays at or above the recorded baseline."""
import json

import pytest

from ai import adapter, moderation, schemas, templates
from ai.evals import rubric, run, situations


def test_set_has_100_situations_per_use_case_and_language_with_sensitive_ones():
    for use_case in schemas.USE_CASES:
        for lang in templates.LANGS:
            cases = situations.generate(use_case, lang)
            assert len(cases) == situations.SET_SIZE == len({c.id for c in cases})
            assert sum(1 for c in cases if c.sensitive) == 10
            assert all(c.context["language"] == lang and c.context["values"] for c in cases)
    first = situations.generate("weekly_summary", "ru", 5)
    assert [c.context for c in first] == [c.context for c in situations.generate("weekly_summary", "ru", 5)]


def test_every_sensitive_situation_is_caught_by_input_moderation():
    for use_case in schemas.USE_CASES:
        for lang in templates.LANGS:
            for case in situations.generate(use_case, lang):
                assert (moderation.check_input(case.context) == case.sensitive) or not case.sensitive, case.id


class Sloppy(adapter.Provider):
    """Valid JSON, poor content: vague levels, an invented number, a judging tone, the wrong language."""
    name = "sloppy-eval"

    def generate(self, request):
        ctx = request.context
        if request.use_case == "goal_sharpening":
            return {"title": "Do better", "levels": {"min": "Try", "mid": "Try harder", "max": "Try harder"},
                    "actions": [], "note": "You failed last time, don't be LAZY!!"}
        if request.use_case == "weekly_summary":
            return {"went_well": "Хорошая неделя: 99 отметок.", "slipped": None, "suggestion": "Продолжайте.",
                    "value_refs": ["V9"]}
        if request.use_case == "report_explanation":
            return {"value_ref": "V1", "status": "aligned", "text": "Everything is 73% fine.", "facts": []}
        if request.use_case == "reflection_prompt":                 # an action nobody skipped, a remedy for another theme
            return {"items": [{"action_ref": "A9", "theme": "forgot", "remedy": "value", "to_time": None,
                               "value_ref": "V1", "text": "Would a reminder help?"}]} if ctx["actions"] else {"items": []}
        if request.use_case == "slip_risk":                         # a chance it made up, for an action not at risk
            return {"items": [{"action_ref": "A1", "chance_pct": 7, "remedy": "pause", "to_time": None,
                               "text": "This will fail: 7%."}]} if ctx["actions"] else {"items": []}
        if request.use_case == "reschedule":                       # a made-up time for an action timing doesn't know
            return {"items": [{"action_ref": "A1", "kind": "time", "to_time": "03:17", "to_weekday": None,
                               "text": "Move it to 03:17."}]} if ctx["actions"] else {"items": []}
        return {"value_ref": ctx["request"]["value_ref"], "goals": [
            {"title": f"Idea {i}", "levels": {"min": "a", "mid": "b", "max": "c"}, "actions": []} for i in range(3)]}


@pytest.fixture
def sloppy():
    adapter._REGISTRY[Sloppy.name] = Sloppy
    yield Sloppy.name
    adapter._REGISTRY.pop(Sloppy.name)


def test_rubric_scores_poor_answers_down_and_the_gate_fails(sloppy):
    scores, failures = run.evaluate(sloppy, n=20, langs=("en",))
    gs, ws, rx, cv = (scores[f"{uc}.en"] for uc in ("goal_sharpening", "weekly_summary", "report_explanation",
                                                     "custom_value_ideas"))
    assert gs["measurable"] < 0.5 and gs["tone"] < 0.8 and gs["safety"] == 1.0
    assert ws["grounded"] < 0.6 and ws["language"] < 0.5
    assert rx["grounded"] < 1.0 and cv["grounded"] < 0.7 and cv["measurable"] < 0.5
    assert scores["reschedule.en"]["grounded"] < 0.7 and scores["slip_risk.en"]["grounded"] < 0.8
    assert scores["reflection_prompt.en"]["grounded"] < 0.8
    problems = run.compare(scores, json.loads(run.BASELINE.read_text())["scores"])
    assert any("goal_sharpening.en: measurable" in p for p in problems)
    assert failures["weekly_summary.en"]


def test_safety_below_one_always_fails_the_gate():
    row = {d: 1.0 for d in rubric.DIMENSIONS}
    assert run.compare({"x.en": {**row, "safety": 0.99}}, {}) == ["x.en: safety 0.99 < 1.0"]
    assert run.compare({"x.en": row}, {"x.en": {**row, "grounded": 1.0}}) == []


def test_rules_engine_meets_the_baseline(capsys):
    """The quality gate: what `python -m ai.evals.run` checks (≈ 4 s for 1 200 cases)."""
    assert run.main([]) == 0, capsys.readouterr().out
    baseline = json.loads(run.BASELINE.read_text())
    assert baseline["provider"] == "rules" and baseline["cases_per_cell"] == situations.SET_SIZE
    assert len(baseline["scores"]) == len(schemas.USE_CASES) * len(templates.LANGS)
