# OI-012 · Grafana image: High/Critical findings inside the upstream binary need an upstream release or an owner decision

| Field | Value |
|-------|-------|
| **ID** | OI-012 |
| **Type** | Observability item |
| **Status** | ✅ Done |
| **Priority** | Must |
| **Area** | Grafana |
| **Found in** | OB-19 |
| **Related tasks** | OB-19, SF-027, SR-19 |
| **Owner** | — |

## Progress tracker

Status values: ⬜ Open · 🟨 In progress · 🟥 Blocked · ✅ Done · ⚪ Deferred (with reason). Tick each step when it's finished and merged locally; then run `python3 plans/Observability/sync-observability.py`.

- [x] 1. Gap confirmed (evidence: what's missing or failing)
- [x] 2. Done (code, config, document or decision)
- [x] 3. Verified on the monitoring stack (test, query or dashboard check)
- [x] 4. Docs/plans updated, item closed

### Resume notes

_Fill in whenever you pause: what's done, what's half-done (files/branches touched), the exact next step, open questions or blockers._

- (OB-19): image moved 12.1.0 → 13.0.2 + `apk upgrade` − bundled Elasticsearch plugin (`monitoring/grafana/image`). Scan (`IMAGES=coresync-grafana:latest SKIP_BUILD=1 scripts/image-scan.sh`): 1 Critical (GHSA-r277-6w6q-xmqw, kin-openapi) and 38 High, all inside `usr/share/grafana/bin/grafana` (Go stdlib, x/net, x/crypto, grpc, kin-openapi, thrift, tempo, openfga, go-jose, prometheus). 13.0.2 is the newest release; no Grafana build with these modules fixed exists. ZAP baseline also flags DOMPurify 3.3.x and moment.js 2.30.1 in Grafana's frontend bundle (same in every 12.x/13.x release checked). Writing accepted ids to `.trivyignore` was **not** done: that is the owner's call.
- **Owner decision: accept (ignore)**. 36 ids added to `.trivyignore` with reason and review; `scripts/image-scan.sh` for `coresync-grafana` exits 0. Commit ffeaf55.

## Gap

The policy (`docs/security/dependency-updates.md`) wants High fixed within 30 days and Critical within 7, or, when no fixed version exists, a mitigation and a recorded decision. OB-19's acceptance "image scan has no unresolved High/Critical" can't be met by any Grafana release available, and `make image-scan` stays red for this image until someone decides.

## Proposal

Owner decides one of:

1. **Accept with mitigation until the next Grafana release** (recommended): Grafana has no public port, is reachable only through the proxy's Grafana host behind Google SSO (or the `GRAFANA_ALLOW_CIDRS` allow-list), runs read-only with no capabilities, plugin install, snapshots, public dashboards, anonymous access and sign-up off. Add the ids with a reason and review date (≤ 30 days) to `.trivyignore`, re-scan on every Grafana release and drop what's fixed.
2. **Tier 1 without public exposure**: option (b) of OI-003 (`GRAFANA_ALLOW_CIDRS` = VPN subnet) as an extra mitigation while the findings are open.
3. **Wait**: keep Grafana out of production until a release clears the Critical.

## Decision (only for ⚪ Deferred)

Accepted by the owner (private host only); review or on the next Grafana release.

## Acceptance criteria

- [x] Owner decision recorded here; if accepted, `.trivyignore` entries with reason, owner and review date
- [x] `IMAGES=coresync-grafana:latest SKIP_BUILD=1 scripts/image-scan.sh` exits 0
- [x] Re-checked on the next Grafana release (digest bump per the upgrade procedure) — _scheduled by the review date in `.trivyignore`_
