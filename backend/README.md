# Backend

The CoreSync API and everything that runs beside it: live notifications, background jobs, the scheduler and the
database migrations. One Python 3.13 codebase, several processes, all started by the root `docker-compose.yml`.

| Folder | Contents |
|--------|----------|
| [`src/`](src/README.md) | The application code |
| [`test/`](test/README.md) | The pytest suite |
| [`scripts/`](scripts/README.md) | One-off developer and data scripts (operator commands live in [`src/scripts/`](src/scripts/README.md)) |
| [`email-templates/`](email-templates/README.md) | MJML sources of the emails |
| [`api-contract/`](api-contract/README.md) | The released API spec and the API changelog |

## Dependencies

`requirements*.txt` are written by hand; the matching `.lock` files pin every package with hashes and are what the
images install. After editing a `.txt`, run `make lock` (also `make lock-embeddings` or `make lock-onnx`) from the root.

| File | Used by |
|------|---------|
| `requirements.txt` | every process |
| `requirements-dev.txt` | tests and linting |
| `requirements-embeddings.txt` | the worker image (local embeddings model) |
| `requirements-onnx.txt` | the API image (the same model as ONNX) |
| `requirements-onnx-export.txt` | the build stage that exports that model |

## Work on it

```sh
cd backend
.venv/bin/python -m pytest -q          # tests; no database needed
.venv/bin/ruff check src test          # lint
```

Settings come from the environment or a git-ignored `backend/.env`; [`.env.example`](.env.example) lists them. Running the whole app:
[local development](../docs/local-development.md).
