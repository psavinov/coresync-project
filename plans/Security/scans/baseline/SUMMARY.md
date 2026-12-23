# SR-03 automated baseline:

Raw outputs are not kept in the repository (secrets redacted by the tools: gitleaks `--redact`; nothing secret was found).
Target: `main` @ fed71d5 plus the working tree; local docker-compose stack for images and ZAP.

## Tools and versions (re-run these for the SR-25 retest)

| Tool | Version | Command / rule sets | Output |
|---|---|---|---|
| Bandit | 1.9.4 (backend venv) | `bandit -r backend/src -x backend/src/frontend -f json` (all severities; `make security` uses `-lll`) | `bandit.json` |
| pip-audit | 2.10.1 | `-r requirements.lock --require-hashes --disable-pip`, same for `requirements-embeddings.lock` | `pip-audit*.json` |
| npm audit | npm 11.9.0 | all deps (`npm audit --json`) in `frontend/coresync` and `backend/email-templates`; `make security` checks `--omit=dev` only | `npm-audit*.json` |
| Semgrep CE | 1.187.0 (`semgrep/semgrep:latest`) | `p/python p/flask p/jwt p/secrets p/javascript p/react` over `backend/src`, `frontend/coresync/src`, `proxy`, `mail`; `--metrics=off` | `semgrep.json` |
| gitleaks | v8.30.1 | `detect --redact` over full history (340 commits) | `gitleaks.json`, `.log` |
| Trivy | 0.77.0 | `config` over the repo; `image --scanners vuln --severity HIGH,CRITICAL --ignore-unfixed` on the 5 local images | `trivy-*.json` |
| hadolint | 2.16.1 | all 4 Dockerfiles | `hadolint.txt` |
| OWASP ZAP | 2.17.1 (`zaproxy:stable`) | `zap-baseline.py` (passive) against web :8080 and API :8000 | `zap-baseline-*.json/.html/.log` |

## Triage

| Source | Result | Verdict |
|---|---|---|
| gitleaks (history) | 0 leaks | ✅ Clean. |
| pip-audit (both locks) | 0 | ✅ |
| Bandit | 2 Medium B615 (`suggestions/embeddings.py` `from_pretrained`), 33 Low | FP: `local_files_only=True` with a pinned local dir. Low B105/B106/B107 are constant names (`"token"`, test defaults); B311 `random` drives public provisional handles, eval fixtures, a load-test script and a stats seed — none are secrets; B110 is a best-effort request-id lookup. |
| Semgrep | 11 warnings | All FP: `raw-html-format` in `unsubscribe_controller` (every value `html.escape`d; the token must verify first) and `dev_email_controller` (dev only); `incorrect-autoescape-disabled` is the plain-text Jinja env (HTML env autoescapes); `insecure-hash-algorithm-sha1` = HIBP-style blocklist, fingerprints, CSP dedup (not security hashes); `python-logger-credential-disclosure` logs a user id / session id (not the secret half of the refresh value) / a config warning without the value. |
| npm audit, prod deps | react-router(-dom) high/moderate | Already allowlisted (`audit-allowlist.json`, review, needs v7). Checked: no route target comes from user input; Help/What's new links are first-party content. Duplicate, not refiled. |
| npm audit, dev deps | 4 critical, 2 high, 19 moderate (frontend); 33 moderate (email templates) | True positive, dev-only → **SF-006** (Low). |
| Trivy images | api + worker: glibc CVE-2026-136270 (HIGH, fix in deb13u6); web, proxy, postfix: 0 | Stale local images: the Dockerfile already runs `apt-get upgrade` at build, so a rebuild picks up the fix. Ops note, not a finding; deploys must rebuild (`make image-scan` exists). |
| Trivy config | DS-0002 `mail/Dockerfile` runs as root; DS-0026 no HEALTHCHECK (web, proxy) | Postfix's master process needs root to bind :25 and drops privileges itself → accepted FP. Healthchecks: compose defines them where needed → SR-19. |
| hadolint | DL3018/DL3008 unpinned apk/apt packages, DL3025 shell-form CMD | Hardening only (reproducibility) → input for SR-18/SR-19, no finding. |
| ZAP baseline | 0 FAIL; web: 5 WARN (cacheable content, CSP notices, timestamp disclosure, modern web app, COEP missing); API: 1 WARN (non-storable) | Informational; already triaged in `docs/security/zap-triage.md` (timestamps, COEP: `require-corp` would break the Google sign-in and Maps frames, CSP `report-uri` kept on purpose); cache/modern-app alerts are informational. |

## Proposed permanent checks

- Keep `make security` as is (gitleaks, pip-audit, Bandit `-lll`, npm audit prod) — it passes today.
- Add a non-blocking `make security-full`: Semgrep with the rule sets above (baseline file of the 11 FPs), npm audit of **all** deps at `--audit-level=high`, hadolint, Trivy config; same commands as this run.
- `make image-scan` before every deploy (already exists) so stale base images (glibc above) don't ship.
- Pre-commit: gitleaks `protect --staged` (cheap, catches secrets before they reach history).
