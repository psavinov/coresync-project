#!/usr/bin/env bash
# B-123: removes old CoreSync image tags so releases don't fill the host disk (B-099: a full disk stops MongoDB).
# For each repository named coresync-* (also with a registry prefix, e.g. ghcr.io/org/coresync-api) it keeps the
# newest KEEP images (default 3: the running release plus rollback targets, docs/runbooks/deploy-rollback.md) and
# every image a container still uses, running or stopped (all tags of one image count as one release); it removes
# the other tags, then dangling images and build cache older than BUILD_CACHE_UNTIL (default 168h). It never touches
# containers or volumes.
# Run as the last deploy step and daily from the host timer (docs/runbooks/production-host.md). DRY_RUN=1 only lists.
set -euo pipefail

keep="${KEEP:-3}"
prefix="${IMAGE_PREFIX:-coresync-}"
cache_until="${BUILD_CACHE_UNTIL:-168h}"
dry="${DRY_RUN:-0}"
case "$keep" in ''|*[!0-9]*) echo "KEEP must be a whole number" >&2; exit 2 ;; esac
if [ "$keep" -lt 1 ]; then echo "KEEP must be at least 1" >&2; exit 2; fi

# Full image ids (sha256:…) of every container, running or stopped: never removed.
in_use=""
containers=$(docker ps -aq)
if [ -n "$containers" ]; then
  # shellcheck disable=SC2086  # one id per word
  in_use=$(docker inspect --format '{{.Image}}' $containers | sort -u)
fi

removed=0
kept=0
repos=$(docker image ls --format '{{.Repository}}' | grep -E "(^|/)${prefix}" | sort -u || true)
for repo in $repos; do
  newest=""   # ids of the newest KEEP images: an image tagged twice (<sha> and latest) is one release
  n=0
  # Newest first; "<none>" tags are dangling and go with the image prune below.
  while IFS='|' read -r _created tag id; do
    [ "$tag" = "<none>" ] && continue
    ref="$repo:$tag"
    if ! printf '%s\n' "$newest" | grep -qxF "$id" && [ "$n" -lt "$keep" ]; then
      newest="$newest
$id"; n=$((n + 1))
    fi
    if printf '%s\n' "$newest" | grep -qxF "$id"; then
      kept=$((kept + 1)); continue
    fi
    if printf '%s\n' "$in_use" | grep -qxF "$id"; then
      echo "keep $ref (used by a container)"; kept=$((kept + 1)); continue
    fi
    if [ "$dry" = 1 ]; then
      echo "would remove $ref"; removed=$((removed + 1))
    elif docker image rm "$ref" >/dev/null; then
      echo "removed $ref"; removed=$((removed + 1))
    else
      echo "could not remove $ref, kept" >&2; kept=$((kept + 1))
    fi
  done < <(docker image ls --no-trunc --format '{{.CreatedAt}}|{{.Tag}}|{{.ID}}' "$repo" | sort -r)
done

if [ "$dry" = 1 ]; then
  echo "dry run: would remove $removed tag(s), keep $kept; dangling images and build cache older than $cache_until not pruned"
  exit 0
fi
docker image prune -f
docker builder prune -f --filter "until=$cache_until"
echo "removed $removed tag(s), kept $kept"
