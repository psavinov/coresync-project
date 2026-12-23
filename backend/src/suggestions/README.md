# Suggestions

Ideas for values, goals and actions. The texts are YAML files in [`content/suggestions/`](../../../content/suggestions/README.md); this package imports and serves them.

| File | Contents |
|------|----------|
| [`content.py`](content.py), [`importer.py`](importer.py), [`models.py`](models.py) | Read, check and import the catalogue |
| [`repository.py`](repository.py) | Cached reads |
| [`controller.py`](controller.py), [`admin_controller.py`](admin_controller.py) | The public and the staff API |
| [`personal.py`](personal.py), [`links.py`](links.py) | Ideas for a user's own values and goals |
| [`ranking.py`](ranking.py), [`events.py`](events.py) | Order by what people accept or dismiss |
| [`embeddings.py`](embeddings.py) | Matches a custom value to the catalogue by meaning, with a local model |
