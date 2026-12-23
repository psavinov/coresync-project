# Dependency and base-image update policy (SF-027, ASVS V15.1.1)

## What is pinned

| Layer | How | Where |
|---|---|---|
| Python packages | `==` pins + hashed locks (`pip install --require-hashes`) | `backend/requirements*.txt`, `*.lock`; `make lockfiles` fails on drift |
| npm packages | `package-lock.json`, `npm ci` | `frontend/coresync`, `backend/email-templates` |
| Base and service images | tag **and** `@sha256:` digest (the readable tag stays) | every `FROM` and compose `image:`; tools in `Makefile` / `scripts/image-scan.sh` |
| CI actions | full commit SHA with the version in a comment | `.github/workflows/ci.yml` |

Builds still run `apt-get upgrade` / `apk upgrade`, so a rebuild picks up OS fixes between digest bumps.

## Remediation time frames

Counted from the day the advisory or fixed image is public, for components that reach production (dev-only tools: next
regular bump, but critical/high advisories there are still fixed within 30 days).

| Severity (CVSS / vendor) | Fix deployed within |
|---|---|
| Critical, or exploited in the wild | **7 days** |
| High | **30 days** |
| Medium | **90 days** |
| Low / informational | next regular update |

If no fixed version exists: mitigate (feature off, WAF/config rule) within the same time frame and record the decision
with a review date in `.trivyignore`, the `npm audit` allowlist or, for Python packages, `PIP_AUDIT_IGNORE` in the
`Makefile`.

## Routine

* Weekly: Dependabot (`.github/dependabot.yml`) opens digest, lockfile and action bump PRs; `make check` and
  `make image-scan` gate them. Without a remote, run `make lock` (Python), `npm update` and re-resolve digests with
  `docker buildx imagetools inspect <image:tag>` by hand.
* On every release: `make security` (gitleaks, pip-audit, Bandit, npm audit) and `make image-scan` (Trivy + SBOM).
* A scanner finding past its time frame blocks the release unless an allowlist entry with owner and review date exists.

## Grafana and the monitoring images

Grafana (`monitoring/grafana/image/Dockerfile`: upstream `grafana-oss` by digest + `apk upgrade`, without the unused
bundled Elasticsearch plugin), Prometheus, Alertmanager and the exporters (`docker-compose.yml`) follow the time frames
above; Dependabot proposes the digests. Grafana upgrade, as one change (OB-19):

1. Read the release notes from the current to the new version (breaking changes, removed `grafana.ini` keys,
   dashboard schema changes). Bump the `FROM` digest (`docker buildx imagetools inspect grafana/grafana-oss:<tag>`).
2. `make dashboards-check`, then `docker compose --profile monitoring up -d --build grafana` locally: every dashboard
   loads, no provisioning errors in the log.
3. `IMAGES=coresync-grafana:latest SKIP_BUILD=1 scripts/image-scan.sh`: compare with the previous scan; findings that
   remain need the "no fixed version" handling above.
4. Production: run `scripts/backup.sh` with `GRAFANA_VOLUME` first (the upgrade migrates the SQLite schema; going back
   means restoring that backup with `scripts/restore_grafana.sh`), deploy, check the edge (`docs/observability/grafana.md`,
   "What was checked") and run `bootstrap.py apply`: it must say "nothing to change".

Status: 12.1.0 → 13.0.2. Details of the remaining upstream findings are withheld in the repository (OI-012).
