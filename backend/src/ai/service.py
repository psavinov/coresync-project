"""`generate()` (I-16.01): the one entry point coaching features call.

    result = ai.service.generate(db, user, "report_explanation", {"value_id": vid}, language="ru")

1. build the pseudonymised context (ai/context.py); a sensitive topic in it → the resources response (I-16.03);
2. return the cached result for the same input if there is one (24 h);
3. ask the provider; validate against the use case's schema and moderate the output; on invalid output retry once with the errors, then
   give up with `AIUnavailable` (callers fall back to catalogue suggestions);
4. map aliases back to real ids (`value_ref` → `value_id`, lists of refs too), cache and return:

    {"use_case", "kind": "draft" | "resources", "provider", "template_version", "language",
     "label": "ai_suggestion", "cached": bool, "output": {...validated...}}

`label` is the transparency marker (plans/16 §16.2: always shown as an "AI suggestion" draft; nothing is created).
"""
import logging
import threading
import time

import metrics

from ai import adapter, cache, context as ctx, moderation, schemas, semantic, templates
from util.time_util import local_now, resolve_timezone, utcnow

log = logging.getLogger(__name__)
MAX_ATTEMPTS = 2
LABEL = "ai_suggestion"


class AIUnavailable(RuntimeError):
    """No valid answer (provider down, timeout, invalid output twice). Fall back; never show raw output.
    `reason` (fallback | timeout | invalid_output) only feeds the metrics."""
    reason = "fallback"


class _Sensitive(Exception):
    def __init__(self, category):
        super().__init__(category)
        self.category = category


def safety_result(use_case, category, language):
    """The resources response (I-16.03): shown instead of a draft; never cached."""
    return {"use_case": use_case, "kind": "resources", "provider": "moderation",
            "template_version": templates.load("safety").version, "language": language, "label": LABEL,
            "cached": False, "output": moderation.resources(category, language)}


def _settings():
    try:
        from flask import current_app
        return current_app.config
    except RuntimeError:
        return {}


def _resolve(value, refs):
    """Output with `<x>_ref` → `<x>_id` and `<x>_refs` → `<x>_ids` (unknown aliases → None / dropped)."""
    if isinstance(value, dict):
        out = {}
        for k, v in value.items():
            if k.endswith("_refs") and isinstance(v, list):
                out[k[:-5] + "_ids"] = [refs[r] for r in v if r in refs]
            elif k.endswith("_ref"):
                out[k[:-4] + "_id"] = refs.get(v)
            else:
                out[k] = _resolve(v, refs)
        return out
    if isinstance(value, list):
        return [_resolve(v, refs) for v in value]
    return value


def call_with_timeout(provider, request):
    """`provider.generate(request)`, giving up after `request.timeout_seconds` (I-16.06: interactive calls wait at
    most 10 s, then the caller falls back to catalogue suggestions). The provider runs in a daemon thread, so a hung
    back-end can't hold the request; it only sees the context dict, never the database or the app."""
    box = {}

    def work():
        try:
            box["output"] = provider.generate(request)
        except BaseException as exc:           # handed to the caller below
            box["error"] = exc

    worker = threading.Thread(target=work, name=f"ai-{request.use_case}", daemon=True)
    worker.start()
    worker.join(request.timeout_seconds)
    if worker.is_alive():
        raise adapter.ProviderTimeout(f"{provider.name}: no answer within {request.timeout_seconds:g} s")
    if "error" in box:
        raise box["error"]
    return box.get("output")


def ask(provider, use_case, language, context_data, template, timeout=None):
    """Provider call with schema validation and one retry. Returns the validated output; AIUnavailable otherwise."""
    errors = ()
    for attempt in range(1, MAX_ATTEMPTS + 1):
        request = adapter.Request(use_case=use_case, language=language, context=context_data, template=template,
                                  schema=schemas.json_schema(use_case), attempt=attempt, errors=tuple(errors),
                                  timeout_seconds=timeout or adapter.INTERACTIVE_TIMEOUT_SECONDS)
        try:
            started = time.monotonic()
            try:
                raw = call_with_timeout(provider, request)
            finally:                                  # OB-07: no prompt, output or user in any label
                metrics.observe("ai_provider_duration_seconds", time.monotonic() - started, provider=provider.name)
            record_usage(provider, _settings())
            output = schemas.validate(use_case, raw)
            verdict = moderation.check_output(output, context_data)                  # I-16.03
            if verdict and verdict[0] == "crisis":
                raise _Sensitive(verdict[1])
            if verdict:
                raise schemas.InvalidOutput(use_case, [f"content: no {verdict[1]} advice"])
            return output
        except schemas.InvalidOutput as exc:
            errors = exc.errors
            log.warning("ai: %s output invalid (attempt %d, provider %s): %s", use_case, attempt, provider.name,
                        exc.errors)
        except adapter.ProviderUnavailable as exc:
            raise _unavailable(str(exc), "timeout" if isinstance(exc, adapter.ProviderTimeout) else "fallback",
                               provider) from exc
    raise _unavailable(f"{use_case}: no valid output after {MAX_ATTEMPTS} attempts", "invalid_output", provider)


def _unavailable(message, reason, provider):
    exc = AIUnavailable(message)
    exc.reason, exc.provider = reason, provider.name
    return exc


def record_usage(provider, settings=None):
    """Tokens and cost of the provider's last call, if it reports them (`provider.last_usage`: input_tokens,
    output_tokens, optional cost_usd). Without cost_usd it is priced from `ai_price_per_mtok`
    ({provider: {"input": usd, "output": usd}} per million tokens) in settings; the `rules` provider reports nothing."""
    usage = getattr(provider, "last_usage", None)
    if not usage:
        return
    prices = ((settings or {}).get("ai_price_per_mtok") or {}).get(provider.name) or {}
    cost = usage.get("cost_usd")
    priced = 0.0
    for direction in ("input", "output"):
        tokens = int(usage.get(f"{direction}_tokens") or 0)
        if tokens:
            metrics.count("ai_tokens_total", tokens, provider=provider.name, direction=direction)
            priced += tokens * float(prices.get(direction) or 0) / 1_000_000
    cost = priced if cost is None else float(cost)
    if cost:
        metrics.count("ai_cost_usd_total", cost, provider=provider.name)


def generate(db, user, use_case, request=None, language="en", today=None, now=None, catalogue=None, provider=None,
             timeout=None):
    """The one entry point; counts every call once in `coresync_ai_requests_total{use_case,provider,outcome}`."""
    if use_case not in schemas.SCHEMAS:
        raise ValueError(f"Unknown AI use case: {use_case}")
    try:
        result = _generate(db, user, use_case, request, language, today, now, catalogue, provider, timeout)
    except AIUnavailable as exc:
        metrics.count("ai_requests_total", use_case=use_case, provider=getattr(exc, "provider", "other"),
                      outcome=exc.reason)
        raise
    outcome = "moderated" if result.get("kind") == "resources" else ("cache_hit" if result.get("cached") else "ok")
    metrics.count("ai_requests_total", use_case=use_case, provider=result.get("provider") or "other", outcome=outcome)
    return result


def _generate(db, user, use_case, request, language, today, now, catalogue, provider, timeout):
    settings = _settings()
    language = templates.resolve_lang(language)
    today = today or local_now(resolve_timezone(user)).date()
    template = templates.load(use_case, (settings.get("ai_template_versions") or {}).get(use_case))
    try:
        provider = provider or adapter.get_provider(settings.get("ai_provider") or "rules")
    except adapter.ProviderUnavailable as exc:
        raise AIUnavailable(str(exc)) from exc

    context = ctx.build(db, user, today, use_case, language, request=request, catalogue=catalogue)

    category = moderation.check_input(context.data, semantic.embedder_for(user, db))  # I-16.03, I-16.12
    if category:
        log.info("ai: %s answered with resources (%s)", use_case, category)
        return safety_result(use_case, category, language)

    cache_key = cache.key(user["_id"], use_case, language, provider.name, template.version, context.data)
    hit = cache.get(db, cache_key, now)
    if hit is not None:
        return {**hit, "cached": True}

    try:
        output = ask(provider, use_case, language, context.data, template, timeout=timeout)
    except _Sensitive as exc:
        return safety_result(use_case, exc.category, language)
    result = {"use_case": use_case, "kind": "draft", "provider": provider.name, "template_version": template.version,
              "language": language, "label": LABEL, "output": _resolve(output, context.refs)}
    cache.put(db, cache_key, user["_id"], use_case, result, now or utcnow())
    return {**result, "cached": False}
