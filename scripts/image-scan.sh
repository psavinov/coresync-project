#!/usr/bin/env bash
# Image scan + SBOM for the release images (plans/11 I-12.17, plans/12 §12.2 Build). Needs Docker only:
# Trivy and syft run from their pinned images against the local Docker daemon.
#
#   scripts/image-scan.sh            build coresync-api, coresync-worker, coresync-web, then scan them
#   SKIP_BUILD=1 scripts/image-scan.sh               scan the images as they are
#   IMAGES="coresync-api" scripts/image-scan.sh       scan a subset
#
# Per image, in build/security/ (git-ignored):
#   <image>-trivy.txt / .json   every known vulnerability, all severities (OS packages + Python/npm libraries)
#   <image>.spdx.json / .cdx.json   SBOM (SPDX and CycloneDX) from syft
# Exit status: non-zero when any image has a CRITICAL vulnerability that has a fix (unfixed ones are reported, not
# gated). Accept a finding only with a reason and a review date in .trivyignore at the repo root.
set -euo pipefail

cd "$(dirname "$0")/.."
TRIVY_IMAGE=${TRIVY_IMAGE:-aquasec/trivy:0.77.0}
SYFT_IMAGE=${SYFT_IMAGE:-anchore/syft:v1.57.2}
IMAGES=${IMAGES:-coresync-api:${IMAGE_TAG:-latest} coresync-worker:${IMAGE_TAG:-latest} coresync-web:${IMAGE_TAG:-latest}}
OUT=build/security
mkdir -p "$OUT"

if [ "${SKIP_BUILD:-0}" != 1 ]; then
  docker compose --profile web build api worker web
fi

SOCK=/var/run/docker.sock
trivy() {
  docker run --rm -v "$SOCK:$SOCK" -v coresync-trivy-cache:/root/.cache/trivy \
    -v "$PWD/$OUT:/out" -v "$PWD/.trivyignore:/.trivyignore:ro" "$TRIVY_IMAGE" "$@"
}

trivy image --download-db-only --quiet
failed=()
for img in $IMAGES; do
  name=${img//[:\/]/-}
  echo "── $img"
  common=(image --skip-db-update --quiet --scanners vuln --ignorefile /.trivyignore)
  trivy "${common[@]}" --format json --output "/out/$name-trivy.json" "$img"
  trivy "${common[@]}" --format table --output "/out/$name-trivy.txt" "$img"
  docker run --rm -v "$SOCK:$SOCK" -v "$PWD/$OUT:/out" "$SYFT_IMAGE" "docker:$img" --quiet \
    -o "spdx-json=/out/$name.spdx.json" -o "cyclonedx-json=/out/$name.cdx.json"
  # Per-target totals ("Total: N (UNKNOWN: …, CRITICAL: …)"), then the gate.
  grep -B2 '^Total:' "$OUT/$name-trivy.txt" | grep -v '^--$' | sed 's/^/   /' || echo "   no known vulnerabilities"
  if ! trivy "${common[@]}" --severity CRITICAL --ignore-unfixed --exit-code 1 --format table "$img" >/dev/null; then
    failed+=("$img")
  fi
done

echo "Reports and SBOMs: $OUT/"
if [ ${#failed[@]} -gt 0 ]; then
  echo "✘ fixable CRITICAL vulnerabilities in: ${failed[*]} (see $OUT/*-trivy.txt)"
  exit 1
fi
echo "✔ no fixable CRITICAL vulnerabilities"
