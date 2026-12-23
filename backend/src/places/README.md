# Places

City autocomplete for the profile, from a local copy of GeoNames. No outside service is called while people type.

| File | Contents |
|------|----------|
| [`importer.py`](importer.py) | Loads the GeoNames files into MongoDB |
| [`controller.py`](controller.py) | `GET /places` and `GET /places/<id>` |

Fill the collection once with `make places`. Without it the city field finds nothing, and the rest of the app works.
