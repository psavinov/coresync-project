"""AI module (I-16.01): pseudonymised context, schemas with retry, 24 h cache, refs mapped back."""
import datetime as dt
import json

import pytest
from ai_fixtures import TODAY, seed

from ai import adapter, cache, context as ctx, schemas, service, templates

EXPLANATION = {"value_ref": "V1", "status": "aligned", "text": "Balanced.", "facts": ["Weight 5"]}


class Scripted(adapter.Provider):
    """Answers with the queued outputs in turn and remembers the requests."""
    name = "scripted"

    def __init__(self, *outputs):
        self.outputs, self.requests = list(outputs), []

    def generate(self, request):
        self.requests.append(request)
        return self.outputs.pop(0) if len(self.outputs) > 1 else self.outputs[0]


def test_context_carries_no_pii(db):
    user = seed(db, private_titles=True)
    data = ctx.build(db, user, TODAY, "weekly_summary", request={"title": "Mail me at ada.lovelace@example.com"}).data
    text = json.dumps(data, ensure_ascii=False).casefold()
    for secret in ("ada", "lovelace", "example.com", "912 345", "345 678", "lisbon", "1990", "female", "europe/",
                   "38.72", "https://", "u1", "val-family", "goal-run", "act-call"):
        assert secret not in text, secret
    assert [v["ref"] for v in data["values"]] == ["V1", "V2"]                 # by importance
    assert data["goals"][1]["title"] == "Run 5k see […]"
    assert data["actions"][0]["summary"] == "Call mom ([…])"
    assert data["request"]["title"] == "Mail me at […]"


def test_context_is_deterministic_and_maps_ids_to_refs(db):
    user = seed(db)
    one = ctx.build(db, user, TODAY, "report_explanation", request={"value_id": "val-health"})
    two = ctx.build(db, user, TODAY, "report_explanation", request={"value_id": "val-health"})
    assert one.data == two.data
    assert one.data["request"] == {"value_ref": "V2"} and one.refs["V2"] == "val-health"
    assert one.data["stats"]["week"]["actions"]["A1"]["done"] == 6
    unknown = ctx.build(db, user, TODAY, "report_explanation", request={"value_id": "someone-elses"})
    assert unknown.data["request"] == {}


@pytest.mark.parametrize("raw, error", [
    ([], "<root>"),
    ({**EXPLANATION, "extra": 1}, "extra"),
    ({**EXPLANATION, "value_ref": "val-family"}, "value_ref"),
    ({**EXPLANATION, "text": "x" * 481}, "text"),
    ({**EXPLANATION, "facts": ["a"] * 5}, "facts"),
])
def test_schemas_refuse_bad_output(raw, error):
    with pytest.raises(schemas.InvalidOutput) as exc:
        schemas.validate("report_explanation", raw)
    assert any(e.startswith(error) for e in exc.value.errors)


def test_invalid_output_is_retried_once_with_the_errors(db):
    user = seed(db)
    provider = Scripted({"value_ref": "V1"}, EXPLANATION)
    result = service.generate(db, user, "report_explanation", {"value_id": "val-family"}, today=TODAY, provider=provider)
    assert [r.attempt for r in provider.requests] == [1, 2]
    assert any("status" in e for e in provider.requests[1].errors)
    assert result["output"]["value_id"] == "val-family" and "value_ref" not in result["output"]
    assert result["label"] == "ai_suggestion" and result["template_version"] == 1

    with pytest.raises(service.AIUnavailable):
        service.generate(db, user, "report_explanation", {"value_id": "val-health"}, today=TODAY,
                         provider=Scripted({"nope": 1}))


def test_same_input_is_cached_for_24_hours(db):
    user = seed(db)
    provider = Scripted(EXPLANATION)
    now = dt.datetime.utcnow().replace(microsecond=0)        # real time: the TTL index on `expires_at` uses the clock
    args = dict(today=TODAY, provider=provider)
    first = service.generate(db, user, "report_explanation", {"value_id": "val-family"}, now=now, **args)
    second = service.generate(db, user, "report_explanation", {"value_id": "val-family"}, now=now + dt.timedelta(hours=23), **args)
    assert (first["cached"], second["cached"]) == (False, True) and len(provider.requests) == 1
    service.generate(db, user, "report_explanation", {"value_id": "val-family"}, now=now + dt.timedelta(hours=25), **args)
    assert len(provider.requests) == 2                                         # expired
    db.values.update_one({"_id": "val-health"}, {"$set": {"weight": 1}})
    service.generate(db, user, "report_explanation", {"value_id": "val-family"}, now=now + dt.timedelta(hours=25), **args)
    assert len(provider.requests) == 3                                         # the data changed
    assert db[cache.COLLECTION].count_documents({"user_id": "u1"}) == 2


def test_unknown_provider_is_unavailable(db, app_ctx, monkeypatch):
    from flask import current_app
    monkeypatch.setitem(current_app.config, "ai_provider", "hosted-without-consent")   # restored after the test
    with pytest.raises(service.AIUnavailable):
        service.generate(db, seed(db), "weekly_summary", today=TODAY)


def test_templates_are_versioned_and_complete():
    for use_case in schemas.USE_CASES:
        template = templates.load(use_case)
        assert template.version >= 1 and template.prompt
        keys = set(template.languages["en"])
        for lang in templates.LANGS:
            assert set(template.languages[lang]) == keys, (use_case, lang)
    assert templates.load("weekly_summary", pinned=1).version == 1
    assert templates.resolve_lang("ru-RU") == "ru" and templates.resolve_lang("de") == "en"


def test_cache_rows_go_with_the_account():
    from util.account_deletion import OWNED_BY_USER_ID
    assert "ai_cache" in OWNED_BY_USER_ID
