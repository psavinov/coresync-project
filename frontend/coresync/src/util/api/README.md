# API client

All calls to the server. Components never use `fetch` directly.

| File | Contents |
|------|----------|
| [`client.js`](client.js) | The HTTP client: token, refresh, errors |
| [`typed.js`](typed.js) | `apiCall()`: checks path, parameters and body against the API's types |
| [`schema.d.ts`](schema.d.ts) | Types generated from the OpenAPI spec. Don't edit |
| [`errorMessages.js`](errorMessages.js) | Server error → message in the user's language |
| `*.api.js` | One file per area: values, goals, actions, report, … |

After an API change, run `make api-types` and then `npm run typecheck`. Prefer `apiCall()` for new calls.
