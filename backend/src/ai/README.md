# AI coach

Drafts and hints for the user: sharpen a goal, explain a report value, sum up the week, suggest a better time. The
default engine is our own rules and templates: no model provider, no data leaves the server. The design, safety rules
and endpoints are described in [`docs/ai/`](../../../docs/ai/README.md); this page is the map of the code.

| Step | Files |
|------|-------|
| Endpoints and access (opt-in, quota, kill switch) | [`controller.py`](controller.py), [`access.py`](access.py) |
| The pipeline | [`service.py`](service.py): context → moderation → cache → provider → schema check |
| What a provider may see | [`context.py`](context.py) (pseudonymised, minimal), [`catalogue.py`](catalogue.py) |
| Engine | [`adapter.py`](adapter.py) (provider interface), [`rules.py`](rules.py) (default engine), [`templates.py`](templates.py) with [`templates/`](templates/README.md) |
| Output and safety | [`schemas.py`](schemas.py), [`moderation.py`](moderation.py) |
| Cache | [`cache.py`](cache.py) (24 hours) |
| Meaning-based matching | [`semantic.py`](semantic.py) |
| Learned from check-ins | [`timing.py`](timing.py) (best times), [`risk.py`](risk.py) (chance of slipping), [`themes.py`](themes.py) and [`theme_examples.py`](theme_examples.py) (what gets in the way) |
| Quick add from a sentence | [`quickadd.py`](quickadd.py) |
| Weekly summary | [`weekly.py`](weekly.py) |
| Quality checks | [`evals/`](evals/README.md) |

Endpoints call `ai.access.run()`, never `service.generate()` directly, so that quota and opt-in always apply.
