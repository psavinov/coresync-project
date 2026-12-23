"""Write the public OpenAPI spec to a file (I-15.03): `python -m scripts.dump_openapi <out.json>` from backend/src.

Built from a test-config app (no database or network needed), staff routes excluded (postman_collection.py includes
them), keys sorted, so the output only changes when the API does. `make api-diff` compares it with the committed snapshot backend/api-contract/openapi.snapshot.json.
"""
import json
import os
import sys


def build(include_staff=False):
    # Only routes and models matter: no .env, placeholder settings, nothing is connected.
    os.environ["CORESYNC_ENV_FILE"] = os.devnull
    os.environ.setdefault("SECRET_KEY", "spec-dump-only-" + "x" * 32)
    os.environ.setdefault("DEV_MODE", "true")
    from api_docs import build_spec
    from app_factory import create_app
    app = create_app({"TESTING": True, "dev_mode": True, "api_base_url": "", "app_base_url": ""})
    spec = build_spec(app, include_staff=include_staff)
    spec.pop("servers", None)          # depends on the environment, not on the API
    return spec


def main(argv):
    if len(argv) != 2:
        print("usage: python -m scripts.dump_openapi <out.json>", file=sys.stderr)
        return 2
    text = json.dumps(build(), indent=1, sort_keys=True, ensure_ascii=False) + "\n"
    with open(argv[1], "w", encoding="utf-8") as fh:
        fh.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
