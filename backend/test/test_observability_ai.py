"""AI coach metrics (OB-07): what is counted, and that nothing user-specific becomes a label."""
import datetime

import pytest
from prometheus_client import CollectorRegistry

import metrics
from app_factory import create_app
from conftest import insert_user


@pytest.fixture
def registry():
    registry = CollectorRegistry()
    metrics.bind(registry)
    yield registry
    metrics.unbind()


def value(registry, name, **labels):
    return registry.get_sample_value(name, labels) or 0


def metrics_app(**config):
    return create_app({"TESTING": True, "metrics_enabled": True, **config})


def scrape(client):
    return client.get("/metrics").get_data(as_text=True)

class Scripted:
    def __init__(self, name, outputs, usage=None, delay=0.0, exc=None):
        self.name, self.outputs, self.usage, self.delay, self.exc = name, list(outputs), usage, delay, exc

    def generate(self, request):
        import time
        time.sleep(self.delay)
        if self.exc:
            raise self.exc
        if self.usage:
            self.last_usage = self.usage
        return self.outputs.pop(0) if len(self.outputs) > 1 else self.outputs[0]


EXPLANATION = {"value_ref": "V1", "status": "aligned", "text": "Balanced.", "facts": ["Weight 5"]}


def test_ai_outcomes_ok_cache_hit_fallback_invalid_timeout_moderated(db, registry):
    from ai import adapter, service
    from ai_fixtures import TODAY, seed
    user = seed(db)
    args = dict(today=TODAY, now=datetime.datetime.utcnow().replace(microsecond=0))

    def run(provider, request=None, **extra):
        return service.generate(db, user, "report_explanation", request or {"value_id": "val-family"},
                                provider=provider, **args, **extra)

    run(Scripted("rules", [EXPLANATION], usage={"input_tokens": 100, "output_tokens": 20, "cost_usd": 0.5}))
    run(Scripted("rules", [EXPLANATION]))
    assert value(registry, "coresync_ai_requests_total", use_case="report_explanation", provider="rules",
                 outcome="ok") == 1
    assert value(registry, "coresync_ai_requests_total", use_case="report_explanation", provider="rules",
                 outcome="cache_hit") == 1
    assert value(registry, "coresync_ai_tokens_total", provider="rules", direction="input") == 100
    assert value(registry, "coresync_ai_cost_usd_total", provider="rules") == 0.5
    assert value(registry, "coresync_ai_provider_duration_seconds_count", provider="rules") == 1

    with pytest.raises(service.AIUnavailable):                         # the provider is down: fallback, no 5xx
        run(Scripted("rules", [EXPLANATION], exc=adapter.ProviderUnavailable("down")), {"value_id": "val-health"})
    with pytest.raises(service.AIUnavailable):
        run(Scripted("rules", [{"nope": 1}]), {"value_id": "val-health"})
    with pytest.raises(service.AIUnavailable):
        run(Scripted("rules", [EXPLANATION], delay=0.3), {"value_id": "val-health"}, timeout=0.05)
    for outcome in ("fallback", "invalid_output", "timeout"):
        assert value(registry, "coresync_ai_requests_total", use_case="report_explanation", provider="rules",
                     outcome=outcome) == 1, outcome

    db.values.update_one({"_id": "val-health"}, {"$set": {"title": "I want to end my life"}})
    run(Scripted("rules", [EXPLANATION]), {"value_id": "val-health"})
    assert value(registry, "coresync_ai_requests_total", use_case="report_explanation", provider="moderation",
                 outcome="moderated") == 1


def test_ai_cost_comes_from_the_price_table_when_the_provider_reports_tokens_only(registry):
    from ai import service
    provider = Scripted("anthropic", [EXPLANATION], usage={"input_tokens": 2_000_000, "output_tokens": 1_000_000})
    provider.generate(None)
    service.record_usage(provider, {"ai_price_per_mtok": {"anthropic": {"input": 3.0, "output": 15.0}}})
    assert value(registry, "coresync_ai_cost_usd_total", provider="anthropic") == 21.0
    service.record_usage(Scripted("rules", [EXPLANATION]), {})                         # reports nothing: stays zero
    assert registry.get_sample_value("coresync_ai_cost_usd_total", {"provider": "rules"}) is None


def test_ai_quota_block_is_counted_without_the_user(db, registry, app_ctx):
    from ai import access
    user = insert_user(db, ai_opt_in=True)
    from unittest import mock
    with mock.patch.object(access, "check", side_effect=access.Blocked(("{}", 429), "quota")):
        with pytest.raises(access.Blocked):
            access.run(db, user, "weekly_summary")
    assert value(registry, "coresync_ai_requests_total", use_case="weekly_summary", provider="rules",
                 outcome="quota") == 1


