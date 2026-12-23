# API documentation

Builds the OpenAPI 3.1 spec from the routes and models, so it can't drift from the code.

| File | Contents |
|------|----------|
| [`openapi.py`](openapi.py) | Generates the spec |
| [`controller.py`](controller.py) | Serves `/api/v1/openapi.json` and, with `API_DOCS` on, a page to browse it |

The public spec leaves out staff and development routes. More: [OpenAPI spec](../../../docs/api/openapi.md), [`backend/api-contract/`](../../api-contract/README.md).
