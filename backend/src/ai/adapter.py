"""Provider adapter (I-16.01, plans/16 §16.3): every back-end answers the same `Request` with raw JSON.

Back-ends, in order of preference:

1. `rules` — the in-house rule/template engine (default; no model, free, fully private) — ai/rules.py (I-16.02).
2. a self-hosted open-weight model (Ollama / llama.cpp / vLLM) — not built yet: the author's cost decision.
3. a hosted LLM API — only with the author's explicit consent (plans/16 §16.4); not built.

A provider only produces output: validation, retries, moderation and caching are the service's job, so a new
back-end is one class with `name` and `generate(request)`. `Request.errors` carries the previous attempt's schema
errors so a model can correct itself; a deterministic engine ignores it.
"""
import importlib
from abc import ABC, abstractmethod
from dataclasses import dataclass, field

INTERACTIVE_TIMEOUT_SECONDS = 10          # goal sharpening and other requests (plans/16 §16.3), enforced by the service
BACKGROUND_TIMEOUT_SECONDS = 60           # jobs (the weekly summary) may wait longer


@dataclass(frozen=True)
class Request:
    use_case: str
    language: str
    context: dict
    template: object                       # templates.Template
    schema: dict = field(default_factory=dict)
    attempt: int = 1
    errors: tuple = ()
    timeout_seconds: float = INTERACTIVE_TIMEOUT_SECONDS


class Provider(ABC):
    name = "abstract"

    @abstractmethod
    def generate(self, request):
        """Raw output (a dict that should match the use case's schema)."""


class ProviderUnavailable(RuntimeError):
    """The back-end can't answer now (timeout, not configured, down): callers fall back to catalogue suggestions."""


class ProviderTimeout(ProviderUnavailable):
    """No answer within the request's time limit (counted separately from a back-end that is down, OB-07)."""


_REGISTRY = {}


def register(cls):
    _REGISTRY[cls.name] = cls
    return cls


def names():
    return tuple(sorted(_REGISTRY))


_BUILT_IN = {"rules": "ai.rules"}         # name → module that registers it (imported on first use)


def get_provider(name="rules"):
    name = name or "rules"
    if name not in _REGISTRY and name in _BUILT_IN:
        try:
            importlib.import_module(_BUILT_IN[name])
        except ModuleNotFoundError:
            pass
    try:
        return _REGISTRY[name]()
    except KeyError:
        raise ProviderUnavailable(f"Unknown AI provider: {name}") from None
