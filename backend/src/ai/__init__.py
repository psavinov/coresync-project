"""AI-assisted coaching (plans/16): one module for every coaching feature.

* `adapter`    — the provider interface and registry (`ai_provider` setting; default `rules`, the in-house engine).
* `templates`  — versioned prompt/template files per use case (`templates/<use_case>.v<N>.json`).
* `context`    — the pseudonymised context a provider sees (aliases instead of ids, no profile data).
* `schemas`    — strict output schemas; invalid output is retried, then refused.
* `cache`      — the same input gives the same output for 24 h (`ai_cache`).
* `service`    — `generate()`: context → moderation → cache → provider (+retry) → moderation → refs resolved.

Docs: docs/ai/README.md.
"""
