# I-08.19 · Local reverse proxy routing `/events/*` without buffering

| Field | Value |
|-------|-------|
| **ID** | I-08.19 |
| **Type** | Technical |
| **Status** | ✅ Done |
| **Estimate** | 0.5 d |
| **Depends on** | I-08.08 |
| **Source** | [`08-notifications-sse.md`](../../08-notifications-sse.md) §8.3.6 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished and merged locally; then run `python3 plans/sync-progress.py`.

- [x] 1. nginx (or Caddy) service in compose: `/events/*` → events, rest → api, `proxy_buffering off`, timeouts ≥ 60 s, HTTP/2 with local TLS
- [x] 2. Acceptance criteria verified, docs/plans updated, task marked ✅

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- Done. `proxy/` (nginx-unprivileged 1.31-alpine, same base as the SPA image, + openssl for the cert): compose service `proxy`, profile `proxy`, https://localhost:8443 (`PROXY_PORT`). Self-signed cert for localhost/127.0.0.1 made on first start by `/docker-entrypoint.d/15-local-cert.sh`, kept in the `proxy-certs` volume. HTTP/2 + TLS 1.2/1.3; `/events/` → events:8001 with `proxy_buffering off`, `proxy_cache off`, gzip off, read/send timeout 1 h; everything else → api:8000 (60 s); `/metrics` → 404 (Prometheus scrapes the services directly). Upstream keep-alive, `X-Forwarded-For/Proto`, client `X-Request-ID` kept or `$request_id`.
- `scripts/proxy_idle_check.sh`: seeds a throwaway user, signs a token in the API container, opens the stream with curl over HTTP/2, idles `IDLE_SECONDS` (330), publishes `proxy.ping` on `user:<id>` and checks it arrives; also `/health/ready` over HTTP/2. `E2E=1` runs it on the E2E stack (proxy :18443).
- Docs: `docs/local-development.md` (how to point the SPA at it, trusting the cert, `TRUST_PROXY`). Not in `make image-scan` (local-only image); add it if the proxy image is ever deployed.

## Value

Reproduces production routing locally (HTTP/2, no buffering, idle timeouts), so SSE problems are found before deploy.

## Acceptance criteria

- [x] Stream survives 5 minutes idle through the proxy (`scripts/proxy_idle_check.sh`: event delivered after 330 s idle over HTTP/2, 16 keep-alives)

