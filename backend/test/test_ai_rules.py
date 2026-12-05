"""In-house rule/template engine (I-16.02): use cases 1, 3, 4; same input → same output; en/ru/es."""
import copy
import datetime as dt

import pytest
from ai_fixtures import TODAY, day, seed
from test_suggestions_personal import RAW

from ai import adapter, catalogue as ai_catalogue, context as ctx, schemas, service, templates
from suggestions import repository
from suggestions.importer import run_import


@pytest.fixture
def catalogue(db):
    repository.clear_cache()
    assert run_import(db, copy.deepcopy(RAW), required_languages=("en",))["ok"]
    yield db
    repository.clear_cache()


def run(db, user, use_case, request=None, lang="en", catalogue=None):
    return service.generate(db, user, use_case, request, language=lang, today=TODAY, catalogue=catalogue)


def test_rules_is_the_default_provider():
    assert adapter.get_provider().name == "rules" and "rules" in adapter.names()


def test_goal_sharpening_borrows_the_closest_catalogue_goal(db, catalogue):
    user = seed(db)
    material = ai_catalogue.for_goal_sharpening(db, "u1", "val-family", "es")
    result = run(db, user, "goal_sharpening", {"title": "cenas en familia cada semana", "value_id": "val-family"},
                 lang="es", catalogue=material)
    out = result["output"]
    assert result["provider"] == "rules" and out["title"] == "cenas en familia cada semana"
    assert out["levels"]["min"] == "Una vez al mes"                       # the template's Spanish levels
    assert out["actions"] == [{"summary": "Pick a date and invite everyone", "target_level": "min"}]   # en fallback
    assert out["note"].startswith("Basado en la idea «Cenar en familia cada semana»")


@pytest.mark.parametrize("lang, mid", [("en", "three times a week"), ("ru", "три раза в неделю"),
                                       ("es", "tres veces por semana")])
def test_goal_sharpening_without_a_match_is_generic_but_measurable(db, lang, mid):
    user = seed(db)
    out = run(db, user, "goal_sharpening", {"title": "Learn the cello", "value_id": "val-health"}, lang=lang)["output"]
    assert out["levels"]["mid"] == f"Learn the cello: {mid}"
    assert [a["target_level"] for a in out["actions"]] == ["min", "mid"]


def test_long_titles_still_fit_the_schema(db):
    user = seed(db)
    title = "Become the kind of person who " + "really " * 30 + "reads"
    out = run(db, user, "goal_sharpening", {"title": title})["output"]
    assert len(out["title"]) <= 120 and all(len(v) <= 120 for v in out["levels"].values())


def test_weekly_summary(db):
    user = seed(db)
    out = run(db, user, "weekly_summary")["output"]
    assert out["went_well"] == "“Family” went well: 6 of 7 planned check-ins done."
    assert out["slipped"] == "“Evening run” slipped: missed 6 of 7 times."
    assert out["suggestion"].startswith("Try moving “Evening run”")
    assert out["value_ids"] == ["val-family", "val-health"]


def test_weekly_summary_celebrates_an_achieved_goal_and_handles_an_empty_week(db):
    user = seed(db)
    db.goals.update_one({"_id": "goal-run"}, {"$set": {"achieved": True, "achieved_date": dt.datetime(2026, 12, 3)}})
    db.action_logs.insert_many([{"user_id": "u1", "action_id": "act-run", "occurrence_date": day(n), "status": "skipped"}
                                for n in range(1, 7)])
    out = run(db, user, "weekly_summary", lang="ru")["output"]
    assert out["went_well"].startswith("Цель достигнута: «Run 5k")
    db.actions.delete_many({})
    db.goals.update_one({"_id": "goal-run"}, {"$set": {"achieved": False}})
    out = run(db, user, "weekly_summary", lang="es")["output"]
    assert out["went_well"].startswith("No había nada planificado") and out["slipped"] is None


@pytest.mark.parametrize("lang", templates.LANGS)
def test_report_explanation(db, lang):
    user = seed(db)
    out = run(db, user, "report_explanation", {"value_id": "val-health"}, lang=lang)["output"]
    context = ctx.build(db, user, TODAY, "report_explanation", request={"value_id": "val-health"}).data
    health = next(v for v in context["values"] if v["ref"] == "V2")
    assert out["value_id"] == "val-health" and out["status"] == health["status"]
    assert f"{health['importance_pct']}%" in out["text"] and f"{health['effort_pct']}%" in out["text"]
    assert len(out["facts"]) >= 3 and "1" in out["facts"][1]                # 1 done in the last 4 weeks
    assert any(f in out["facts"][-1] for f in ("measurable", "измеримых", "medibles"))   # GOALS_WITHOUT_TARGETS


def test_same_input_same_output(db, catalogue):
    user = seed(db)
    provider = adapter.get_provider()
    for use_case, request in (("goal_sharpening", {"title": "family dinners", "value_id": "val-family"}),
                              ("weekly_summary", None), ("report_explanation", {"value_id": "val-family"})):
        material = ai_catalogue.for_goal_sharpening(db, "u1", "val-family", "en") if use_case == "goal_sharpening" else None
        data = ctx.build(db, user, TODAY, use_case, request=request, catalogue=material).data
        template = templates.load(use_case)
        outputs = {repr(service.ask(provider, use_case, "en", copy.deepcopy(data), template)) for _ in range(5)}
        assert len(outputs) == 1
        schemas.validate(use_case, eval(outputs.pop()))                     # noqa: S307 (our own repr)


def test_bad_requests_are_unavailable_not_garbage(db):
    user = seed(db)
    with pytest.raises(service.AIUnavailable):
        run(db, user, "report_explanation", {"value_id": "missing"})
    with pytest.raises(service.AIUnavailable):
        run(db, user, "goal_sharpening", {"title": "   "})
