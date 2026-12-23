# SR-19 · Infrastructure, containers and deployment

| Field | Value |
|-------|-------|
| **ID** | SR-19 |
| **Type** | Review |
| **Status** | ✅ Done |
| **Phase** | P4 · Platform & operations |
| **Estimate** | 0.5 d |
| **Depends on** | SR-02 |
| **Standards** | CIS Docker Benchmark, ASVS V13.4 |
| **Related tasks** | plan 00 (options A–D), plan 12, B-028 |
| **Owner** | Claude (review pass) |

## Progress tracker

Status values: ⬜ Not started · 🟨 In progress · 🟥 Blocked · ✅ Done. Tick each step when it's finished; then run `python3 plans/Security/sync-security.py`.

- [x] 1. Scope confirmed: code paths, routes and data listed
- [x] 2. Review checklist walked (every item ticked or marked N/A with a reason)
- [x] 3. Suspected issues verified (PoC, test or config evidence)
- [x] 4. Findings filed as `Findings/SF-NNN-*.md` and listed below
- [x] 5. Summary written, outputs saved, review marked ✅

### Resume notes

- **Update:** "open" below means at the time of this review. Now: fixed: SF-028, SF-030; accepted: SF-012; in progress: SF-029.
- Done. SF-030 fixed (a3530d2, live-verified); SF-028, SF-029 open; SF-012 (ports on all interfaces) already open.

## Objective

Each deployment option (A–D) is hardened by default, and a single container compromise doesn't hand over everything.

## Scope

**In:**

- Dockerfiles, compose files, nginx configs, local proxy, deployment docs A–D, runbooks, admin access paths

**Out:** see README rules of engagement.

## Review checklist

- [x] Non-root / read-only / caps / limits → images: api+worker uid 10001, web+proxy nginx uid 101, postfix root by design (accepted in SR-03); official mongo/redis drop to their user. **Compose sets no `cap_drop`, `no-new-privileges`, `read_only`, limits → SF-029**
- [x] Network segmentation → one default network; every service publishes a host port (SF-012, local); no production compose with internal networks → SF-029. Prometheus `/metrics` blocked at the proxy, token outside dev
- [x] nginx → proxy: `server_tokens off`, TLS 1.2+, `client_max_body_size 2m`, read timeouts (60 s API, 1 h SSE), request id passthrough; rate limits in the app (Redis). SPA: `server_tokens off`, security headers on every location, no autoindex, source maps 404. **Dotfiles were served (`/.DS_Store` 200) → SF-030 (fixed, rebuilt and re-checked: 404; security.txt 200)**
- [x] Admin access → `/api/v1/admin/*` optional IP allow-list (`ADMIN_IP_ALLOWLIST`) + staff MFA (SR-06); deployment option A: SSH + firewall from admin IPs, analytics over WireGuard/SSH tunnel; Grafana anonymous Viewer in the local profile (SF-012). Production Grafana/DB console access to be verified on the host (SR-24)
- [x] Docker socket → never mounted into app containers; only `scripts/image-scan.sh` mounts it into the Trivy/syft tool containers on the developer machine
- [x] Host hardening → deployment-options covers firewalls, managed patching (B/C); option A lists OS updates as the operator's job but no checklist (unattended-upgrades, SSH keys only, fail2ban) → folded into SF-029's prod baseline
- [x] SR-02 trusted-network assumption → partly false: Postfix trusts every RFC 1918 range and DKIM-signs for it → **SF-028**; Mongo/Redis require auth (B-028), so the network isn't the only control there

## Method & tools

Trivy config, hadolint, docker-bench-security, manual review

## Outputs

- Findings filed: SF-028, SF-029, SF-030 (fixed); related open: SF-012

## Findings

| ID | Finding | Severity | Status |
|----|---------|----------|--------|
| [SF-028](Findings/SF-028-postfix-trusts-all-private-ranges.md) | Postfix relays and DKIM-signs for every private range without SMTP AUTH | Medium | ⬜ Open |
| [SF-029](Findings/SF-029-no-production-container-hardening.md) | No hardened production compose (caps, no-new-privileges, read-only, limits, networks) | Low | ⬜ Open |
| [SF-030](Findings/SF-030-spa-serves-dotfiles.md) | SPA served /.DS_Store (no hidden-file rule) | Low | ✅ Fixed |

## Summary

**Covered:** 4 Dockerfiles, compose services and profiles, proxy and SPA nginx configs, Postfix/OpenDKIM config,
deployment options A–D for admin access and host duties, live requests against the local web container.

**Solid:** non-root app images, pip-free runtime, metrics never routed publicly, strict API headers, SPA security
headers re-included per location, no Docker socket in app containers.

**Fixed inline:** SF-030 (dotfiles neither shipped nor served; `/.well-known/` kept).

**Open:** SF-028 (most relevant: mail relay trust), SF-029, SF-012. Not done: docker-bench-security and a Trivy
config run on a production-like host (SR-24).

## Acceptance criteria

- [x] Every checklist item is ticked or N/A with a reason
- [x] Every confirmed issue has an SF file; no finding lives only in notes
- [x] Outputs saved and linked above
