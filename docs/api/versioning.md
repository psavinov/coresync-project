# API versioning (I-15.01)

The API is served under **`/api/v1`**: `/api/v1/users/<id>/values`, `/api/v1/auth/refresh`,
`/api/v1/events/stream` and so on. Infrastructure paths stay unversioned: `/health/live`, `/health/ready`,
`/metrics`, `/ping`. Routes that were born under `/api/v1` (admin, storage, avatars, analytics ingestion, CSP
reports) are unchanged.

- **Additive changes** (new endpoints, new optional fields, new error codes) stay in v1.
- **Breaking changes** (removing or renaming fields, changing meaning or types, tightening validation) go to
  `/api/v2`, with v1 kept alongside for at least one release.

## During the private beta

No breaking changes in v1 while the beta runs (BR-08): only additive changes, each listed in
[CHANGELOG.md](../../backend/api-contract/CHANGELOG.md), with `make api-diff` green. Clients must be tolerant readers: ignore unknown fields and
show `errors.generic` for an unknown error code (the SPA does: `toUserMessage`; `errorCodes.test.js` checks every
code it can get is translated). A tab older than a deploy reloads itself when a lazy chunk is gone (BR-05). Native
clients get `min_supported_version`/`latest_version` from `GET /api/v1/app-config` ([app-config.md](app-config.md)) to force an upgrade.

## The old paths

For now, every route also answers at its old, unprefixed path (`/users/<id>/values`). How is
set by `LEGACY_API_PATHS` (`backend/src/util/api_version.py`):

| Value | Old path answers with |
|-------|-----------------------|
| `alias` (default) | the same response, plus `Deprecation: @<unix time>` (RFC 9745), `Sunset: <date>` (RFC 8594, `LEGACY_API_SUNSET`, default in `backend/src/config.py`) and `Link: </api/v1/…>; rel="successor-version"` |
| `redirect` | `308 Permanent Redirect` to the `/api/v1` path (method and body are kept) |
| `off` | `404 NOT_FOUND` |

Plan: ship `alias` (this release), then `redirect`, then `off`; after `off`, register the blueprints under the prefix
directly and delete the alias code, the SPA's refresh fallback and the `/auth` copy of the refresh cookie.

## Sessions

The refresh cookie is path-scoped. While the old paths are aliases it is set on both `/api/v1/auth` and `/auth`, so
older tabs and the new SPA both refresh. Sessions started before the switch only have the `/auth` cookie: the SPA
retries a 401 refresh once at `/auth/refresh`, whose answer sets both.

## Proxy and tests

`proxy/default.conf` routes `/api/v1/events/*` (and `/events/*`) to the events service. `make backend` runs the test
suite twice: against `/api/v1` (the test client adds the prefix) and with `TEST_API_PATHS=legacy` against the old
paths.
