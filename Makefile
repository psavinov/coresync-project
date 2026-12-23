# Local quality gate (I-12.16): `make check` runs what CI runs and exits non-zero on the first failure.
#   make check          everything below
#   make backend | frontend | security | budget | metrics-check    one part
#   make ai-evals       offline AI eval set vs baseline (I-16.10); `make backend` runs it when backend/src/ai changed
#   make install        exact dependencies from the lockfiles (npm ci, pinned pip requirements)
#   make places         download GeoNames cities15000 and import them into the running compose stack (B-040)
#   make verify-no-change   behaviour safety net for refactors (Simplification CS-02); VISUAL=1 / E2E=1 add Docker suites
# gitleaks runs from PATH or, failing that, Docker; SKIP_GITLEAKS=1 skips it (e.g. offline).

SHELL := /bin/bash
.SHELLFLAGS := -eu -o pipefail -c
PY := backend/.venv/bin/python
# The backend targets Python 3.13 (as in the Docker image); plain python3 may be an older system build.
PYTHON313 ?= $(shell command -v python3.13 || echo python3)
FE := frontend/coresync
COVERAGE_MIN := 90

.PHONY: dashboards dashboards-check metrics-check metrics-docs alert-rules-test check install backend frontend security budget gitleaks lockfiles lighthouse lock lock-embeddings lock-onnx e2e image-scan zap api-diff api-snapshot api-types api-types-check api-postman ai-evals verify-no-change verify-baseline places licences licences-check

check: lockfiles backend frontend security budget metrics-check licences-check
	@echo "✔ make check passed"

install:
	cd backend && $(PYTHON313) -m venv .venv && .venv/bin/pip install --require-hashes -r requirements-dev.lock
	cd $(FE) && npm ci

lockfiles:
	@cd $(FE) && npm ls --all >/dev/null || { echo "✘ node_modules doesn't match package-lock.json: run 'npm ci'"; exit 1; }
	@$(PY) -c 'import re,sys; bad=[f"{f}:{n}: {l.strip()}" for f in sys.argv[1:] for n,l in enumerate(open(f),1) \
	  if (x:=l.split("#")[0].strip()) and not x.startswith("-r ") and not re.fullmatch(r"[A-Za-z0-9_.\[\],-]+==\S+",x)]; \
	  print("\n".join(bad)) or sys.exit(1) if bad else None' backend/requirements.txt backend/requirements-dev.txt \
	  || { echo "✘ every Python requirement must be pinned with =="; exit 1; }
	@$(PY) backend/scripts/check_locks.py backend   # hashed .lock files match the pins (I-12.16)

backend:
	cd backend && .venv/bin/python -m ruff check src test
	cd backend && .venv/bin/python -m pytest -q --cov=src --cov-report=term --cov-fail-under=$(COVERAGE_MIN)
	cd backend && TEST_API_PATHS=legacy .venv/bin/python -m pytest -q -p no:cacheprovider   # I-15.01: old paths still answer
	cd backend/email-templates && npm run -s check
	@if git diff --quiet HEAD -- backend/src/ai && git diff --quiet $$(git merge-base HEAD origin/master 2>/dev/null || echo HEAD) HEAD -- backend/src/ai; \
	  then echo "AI code unchanged: evals skipped"; else $(MAKE) --no-print-directory ai-evals; fi

ai-evals:
	cd backend/src && ../.venv/bin/python -m ai.evals.run   # I-16.10; --update-baseline after an intended change

frontend: api-types-check
	cd $(FE) && npm run -s lint
	cd $(FE) && npm run -s typecheck
	cd $(FE) && npm run -s test:coverage
	cd $(FE) && npm run -s i18n:check
	cd $(FE) && npm run -s check:contrast

# Accepted until the review date, then the audit fails again (docs/security/dependency-updates.md).
# CVE-2026-137940 (Pillow, medium, no fixed release): crash in ImageMath division, which neither our code nor a dependency
# calls (uploads: backend/src/util/images.py). Owner: repository owner. Review by 2027-03-22, or when Pillow > 13.0.0 is out.
PIP_AUDIT_IGNORE := $(shell [ $$(date +%Y%m%d) -le 20270322 ] && echo --ignore-vuln CVE-2026-137940)

security: gitleaks
	cd backend && .venv/bin/python -m pip_audit -r requirements.lock --require-hashes --disable-pip $(PIP_AUDIT_IGNORE)   # full transitive set (I-12.16)
	cd backend && .venv/bin/python -m bandit -q -r src -x src/frontend -lll
	cd $(FE) && npm run -s audit

gitleaks:
ifeq ($(SKIP_GITLEAKS),1)
	@echo "gitleaks skipped (SKIP_GITLEAKS=1)"
else
	@if command -v gitleaks >/dev/null; then gitleaks detect --no-banner --redact --source .; \
	elif command -v docker >/dev/null; then docker run --rm -v "$$PWD:/repo" zricethezav/gitleaks:latest detect --no-banner --redact --source /repo; \
	else echo "✘ gitleaks not found (install it, or SKIP_GITLEAKS=1)"; exit 1; fi
endif

budget:
	cd $(FE) && npm run -s build     # postbuild: CSS / font / initial-JS budgets (I-04.26) + no pseudo-locale

# I-12.16: regenerate the hashed Python lockfiles after changing backend/requirements*.txt (needs PyPI).
# pip-tools 7.4 doesn't run on the pip the app venv pins (26.x), so it gets its own small venv.
LOCKTOOLS := backend/.venv-locktools
lock:
	test -x $(LOCKTOOLS)/bin/pip-compile || { $(PYTHON313) -m venv $(LOCKTOOLS) && $(LOCKTOOLS)/bin/pip install -q "pip<25.1" pip-tools==7.4.1; }
	cd backend && .venv-locktools/bin/pip-compile -q --generate-hashes --strip-extras --allow-unsafe --no-header -o requirements.lock requirements.txt
	cd backend && .venv-locktools/bin/pip-compile -q --generate-hashes --strip-extras --allow-unsafe --no-header -o requirements-dev.lock requirements-dev.txt
	@# pip-compile writes this machine's absolute path into the "via" comments: keep it relative
	cd backend && sed -i.bak "s#-r $$PWD/#-r #" requirements-dev.lock && rm requirements-dev.lock.bak

# I-03.18: the worker image's lock (requirements.txt + CPU torch + transformers). Linux wheels, so it is compiled in
# a python:3.13-slim container (backend/scripts/lock_embeddings.sh).
lock-embeddings:
	docker run --rm -v "$(CURDIR)/backend:/w" -w /w python:3.13-slim sh scripts/lock_embeddings.sh

# I-16.12: the API image's onnxruntime set and the build stage's ONNX export tools (Linux wheels, same container).
lock-onnx:
	docker run --rm -v "$(CURDIR)/backend:/w" -w /w python:3.13-slim sh scripts/lock_onnx.sh

# I-15.03: breaking-change check of the public API against the committed snapshot (oasdiff in Docker; not part of
# `make check`). Unacknowledged ERR-level changes fail; acknowledge them in backend/api-contract/CHANGELOG.md (see that file).
OASDIFF := tufin/oasdiff:v1.42.0@sha256:e40b7fc48900e9d25da18a3dfe0d81b6df2ffa15f3e118b93ee75292ce3b7f6e
API_DIFF_DIR := backend/.api-diff
api-diff:
	@mkdir -p $(API_DIFF_DIR)
	cd backend/src && ../.venv/bin/python -m scripts.dump_openapi ../.api-diff/current.json
	docker run --rm -v "$(CURDIR):/w" -w /w $(OASDIFF) breaking backend/api-contract/openapi.snapshot.json $(API_DIFF_DIR)/current.json --format json > $(API_DIFF_DIR)/breaking.json
	cd backend/src && ../.venv/bin/python -m scripts.api_diff ../.api-diff/breaking.json ../../backend/api-contract/CHANGELOG.md

# I-15.07: TypeScript types for the SPA's API layer from the current spec (src/util/api/schema.d.ts, committed).
api-types:
	@mkdir -p $(API_DIFF_DIR)
	cd backend/src && ../.venv/bin/python -m scripts.dump_openapi ../.api-diff/current.json
	cd $(FE) && npm run -s api:types

# Postman collection and environment from the current spec (docs/api/postman/, committed; test_postman_collection.py checks them).
api-postman:
	cd backend/src && ../.venv/bin/python -m scripts.postman_collection

# OB-02: metric guardrails (closed label lists, no user data in labels, buckets, gauge modes, docs in sync with the code).
# `make metrics-docs` regenerates the table in monitoring/metrics.md after a metric was added.
metrics-check:
	cd backend && .venv/bin/python -m pytest -q -p no:cacheprovider test/test_metric_cardinality.py
	cd backend/src && ../.venv/bin/python -m scripts.metrics_catalog --check

metrics-docs:
	cd backend/src && ../.venv/bin/python -m scripts.metrics_catalog

# SF-033: promtool syntax check + unit tests of the alert rules (monitoring/alerts.yml, alerts.test.yml).
PROMTOOL_IMAGE := prom/prometheus:v3.17.0@sha256:a6f2ddb4d32d78318cb4b13444db5bc15121785be19b74599ae1067a9a20761c
ALERTMANAGER_IMAGE := prom/alertmanager:v0.35.1@sha256:4e3d029e69c7f61dd53a2b31a3dc427a2b81736cffca185c0854075e07969e36
alert-rules-test:
	docker run --rm -v "$(CURDIR)/monitoring:/m:ro" --entrypoint /bin/promtool $(PROMTOOL_IMAGE) check rules /m/alerts.yml /m/rules.yml
	docker run --rm -v "$(CURDIR)/monitoring:/m:ro" --entrypoint /bin/promtool $(PROMTOOL_IMAGE) test rules /m/alerts.test.yml
	docker run --rm -v "$(CURDIR)/monitoring:/m:ro" --entrypoint /bin/promtool $(PROMTOOL_IMAGE) test rules /m/alerts.long.test.yml
	# OB-20: the production Prometheus config and the Alertmanager example (fake secret files stand in for the real ones)
	docker run --rm -v "$(CURDIR)/monitoring:/etc/prometheus:ro" --entrypoint /bin/sh $(PROMTOOL_IMAGE) -c \
	  'mkdir -p /tmp/s && echo token > /tmp/s/t && sed "s#/run/secrets/metrics_token#/tmp/s/t#" /etc/prometheus/prometheus.prod.yml > /tmp/p.yml && promtool check config /tmp/p.yml'
	docker run --rm -v "$(CURDIR)/monitoring:/m:ro" --entrypoint /bin/sh $(ALERTMANAGER_IMAGE) -c \
	  'echo pw > /tmp/pw && sed "s#/run/secrets/alertmanager_smtp_password#/tmp/pw#" /m/alertmanager.prod.yml.example > /tmp/am.yml && amtool check-config /m/alertmanager.yml /tmp/am.yml'

# OB-15: Grafana dashboards are code (monitoring/grafana/spec -> dashboards/*/*.json). `make dashboards` regenerates,
# `make dashboards-check` lints (stale JSON, panel count, units, queries parse via promtool, metrics in the catalog).
dashboards:
	python3 monitoring/grafana/build_dashboards.py

dashboards-check:
	python3 monitoring/grafana/dashboards_check.py

# Part of `make frontend`: fails when schema.d.ts no longer matches the backend (run `make api-types`).
# BR-09: licences of what we ship; `licences` rewrites frontend/coresync/public/third-party-notices.txt (commit it).
licences:
	backend/.venv/bin/python scripts/licence_report.py

licences-check:
	backend/.venv/bin/python scripts/licence_report.py --check

api-types-check:
	@mkdir -p $(API_DIFF_DIR)
	@cd backend/src && ../.venv/bin/python -m scripts.dump_openapi ../.api-diff/current.json
	@cd $(FE) && npx openapi-typescript ../../backend/.api-diff/current.json --default-non-nullable false -o ../../backend/.api-diff/schema.d.ts >/dev/null 2>&1
	@cmp -s backend/.api-diff/schema.d.ts $(FE)/src/util/api/schema.d.ts || { echo "✘ src/util/api/schema.d.ts is out of date: run 'make api-types'"; exit 1; }

# After a release: the current spec becomes the baseline.
api-snapshot:
	cd backend/src && ../.venv/bin/python -m scripts.dump_openapi ../../backend/api-contract/openapi.snapshot.json

# I-04.26: Lighthouse on the production preview (needs local Chrome; not part of `make check`).
lighthouse:
	cd $(FE) && npm run -s lighthouse

# I-12.15: Playwright E2E against the isolated compose stack `coresync-e2e` (needs Docker; not part of `make check`).
e2e:
	cd $(FE) && npm run -s e2e

# I-12.17: build the api + web images, scan them with Trivy (fails on fixable CRITICAL CVEs) and write SBOMs (syft)
# to build/security/. Needs Docker; not part of `make check`. SKIP_BUILD=1 scans the existing images.
image-scan:
	scripts/image-scan.sh

# I-13.16: OWASP ZAP baseline (SPA) + authenticated active API scan on the E2E stack; fails on High alerts.
# Needs Docker; not part of `make check`. Reports in build/security/zap/.
zap:
	scripts/zap-scan.sh

# Simplification CS-02: proves a refactor changed nothing observable. Every step compares with a committed baseline:
#   API contract per route/status (backend/test/contract/api-contract.json, recorded from the whole suite)
#   OpenAPI document byte for byte (backend/test/contract/openapi.json)
#   job catalogue + scheduled pipelines on a seeded DB (backend/test/snapshots/jobs), emails (backend/test/snapshots/email)
#   requests built by every SPA API function (src/__tests__/api/__snapshots__), both test suites, both API paths
#   lint, types, i18n keys, contrast, CSS/font/JS budgets; VISUAL=1: screenshots en/ru/es × light/dark; E2E=1: Playwright
# A baseline is only re-recorded (`make verify-baseline`) after its diff was reviewed as non-functional.
verify-no-change:
	cd backend && .venv/bin/python -m ruff check src test
	cd backend && API_CONTRACT=check .venv/bin/python -m pytest -q -p no:cacheprovider
	cd backend && TEST_API_PATHS=legacy .venv/bin/python -m pytest -q -p no:cacheprovider
	cd backend/email-templates && npm run -s check
	@mkdir -p $(API_DIFF_DIR)
	@cd backend/src && ../.venv/bin/python -m scripts.dump_openapi ../.api-diff/verify.json
	@cmp -s backend/test/contract/openapi.json $(API_DIFF_DIR)/verify.json \
	  || { diff <(head -c 200000 backend/test/contract/openapi.json) <(head -c 200000 $(API_DIFF_DIR)/verify.json) | head -40; \
	       echo "✘ OpenAPI document changed"; exit 1; }
	@echo "✔ OpenAPI document unchanged"
	$(MAKE) --no-print-directory api-types-check
	cd $(FE) && npm run -s lint && npm run -s typecheck
	cd $(FE) && CI=1 npx vitest run
	cd $(FE) && npm run -s i18n:check && npm run -s check:contrast
	cd $(FE) && npm run -s build
	@if [ "$${VISUAL:-}" = 1 ]; then cd $(FE) && npm run -s test:visual; else echo "visual screenshots skipped (VISUAL=1 runs them; needs Docker)"; fi
	@if [ "$${E2E:-}" = 1 ]; then $(MAKE) --no-print-directory e2e; else echo "E2E skipped (E2E=1 runs it; needs Docker)"; fi
	@echo "✔ verify-no-change passed"

# B-040: city search (I-05.15) needs the GeoNames import; without it `GET /places` answers 503 PLACES_NOT_IMPORTED.
# Downloads once into build/geonames/ (CC BY 4.0, credit "GeoNames"); ALT_NAMES=1 adds alternateNamesV2 (~400 MB) for
# display names in en/ru/es. API_CONTAINER picks the container (default: the compose api service).
GEONAMES_DIR := build/geonames
GEONAMES_URL := https://download.geonames.org/export/dump
API_CONTAINER ?= $(shell docker compose ps -q api 2>/dev/null)
places:
	@[ -n "$(API_CONTAINER)" ] || { echo "✘ api container not running: docker compose up -d"; exit 1; }
	@mkdir -p $(GEONAMES_DIR)
	@[ -s $(GEONAMES_DIR)/cities15000.zip ] || curl -fL --retry 2 -o $(GEONAMES_DIR)/cities15000.zip $(GEONAMES_URL)/cities15000.zip
	@if [ "$${ALT_NAMES:-}" = 1 ]; then [ -s $(GEONAMES_DIR)/alternateNamesV2.zip ] \
	  || curl -fL --retry 2 -o $(GEONAMES_DIR)/alternateNamesV2.zip $(GEONAMES_URL)/alternateNamesV2.zip; fi
	docker cp $(GEONAMES_DIR)/cities15000.zip $(API_CONTAINER):/tmp/cities15000.zip
	@if [ "$${ALT_NAMES:-}" = 1 ]; then docker cp $(GEONAMES_DIR)/alternateNamesV2.zip $(API_CONTAINER):/tmp/alternateNamesV2.zip; fi
	docker exec $(API_CONTAINER) python -m places.importer --cities /tmp/cities15000.zip \
	  $$([ "$${ALT_NAMES:-}" = 1 ] && echo --alternate-names /tmp/alternateNamesV2.zip)
	@docker exec -u 0 $(API_CONTAINER) rm -f /tmp/cities15000.zip /tmp/alternateNamesV2.zip

verify-baseline:
	cd backend && API_CONTRACT=record UPDATE_SNAPSHOTS=1 .venv/bin/python -m pytest -q -p no:cacheprovider
	cd backend/src && ../.venv/bin/python -m scripts.dump_openapi ../test/contract/openapi.json
	cd $(FE) && npx vitest run -u src/__tests__/api/requests.characterization.test.js
	@echo "baselines re-recorded: review 'git diff' before committing"
