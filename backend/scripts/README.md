# Backend developer scripts

Scripts for building data files, checking lockfiles and measuring. None of them is needed to run the app. Commands
for operating a running system (roles, keys, seeds) are in [`backend/src/scripts/`](../src/scripts/README.md).

| Script | What it does |
|--------|--------------|
| [`check_locks.py`](check_locks.py) | Checks that the lockfiles match `requirements*.txt` (part of `make check`) |
| [`lock_embeddings.sh`](lock_embeddings.sh), [`lock_onnx.sh`](lock_onnx.sh) | Compile the lockfiles of the embeddings extras |
| [`fetch_embeddings_model.py`](fetch_embeddings_model.py), [`export_embeddings_onnx.py`](export_embeddings_onnx.py) | Download the pinned model and export it to ONNX, during the image builds |
| [`eval_custom_value_mapping.py`](eval_custom_value_mapping.py) | Compares keyword and embedding matching of custom values |
| [`import_suggestions.py`](import_suggestions.py) | Imports the suggestion catalogue |
| [`import_places.py`](import_places.py) | Imports GeoNames cities for the city field (`make places`) |
| [`build_password_blocklist.py`](build_password_blocklist.py) | Rebuilds the list of leaked passwords |
| [`update_disposable_domains.py`](update_disposable_domains.py) | Refreshes the list of throwaway email domains |
| [`explain_queries.py`](explain_queries.py) | Finds collection scans behind the GET endpoints, on a real MongoDB |
| [`matching_load_test.py`](matching_load_test.py) | Times the nightly matching job with synthetic users |
| [`suggestion_acceptance_report.py`](suggestion_acceptance_report.py) | Prints how often suggestions are accepted (read-only) |
| [`purge_retired_fields.py`](purge_retired_fields.py) | Deletes profile fields the app no longer collects; read [the notice rules](../../docs/privacy/retired-fields.md) first |
