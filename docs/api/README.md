# API docs

Conventions of the public API, `/api/v1`. The list of endpoints is the generated OpenAPI spec.

| Document | Topic |
|----------|-------|
| [`openapi.md`](openapi.md) | The spec: where it is and how it's generated |
| [`postman/`](postman/README.md) | Postman collection: every endpoint with an example request |
| [`versioning.md`](versioning.md) | Versions, and what counts as a breaking change |
| [`error-codes.md`](error-codes.md) | Error format and all codes |
| [`pagination.md`](pagination.md) | Lists in pages |
| [`concurrency.md`](concurrency.md) | Avoiding overwritten changes (`ETag`, `If-Match`) |
| [`idempotency.md`](idempotency.md) | Repeating a create request safely |
| [`mobile-auth.md`](mobile-auth.md) | Sign-in for native apps |
| [`app-config.md`](app-config.md) | Settings for native apps |
| [`devices.md`](devices.md) | Registering a device for push |
| [`calendar-feed.md`](calendar-feed.md) | Calendar subscription |
| [`import.md`](import.md) | Importing goals and habits |
| [`webhooks.md`](webhooks.md) | Outgoing webhooks and how to check their signature |

Start with the first three. Changes: [API changelog](../../backend/api-contract/CHANGELOG.md).
