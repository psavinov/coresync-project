#!/usr/bin/env bash
# CS-01 / CS-19: collect simplification metrics into metrics/<baseline|after>/.
# Usage: plans/Simplification/metrics/collect.sh baseline|after
# Tools live outside the project (no project dependency changes): set TOOLS to a folder with
#   py/  (venv: radon, vulture)   node_modules/.bin/  (cloc, jscpd, knip, madge)
# Bootstrap: python3 -m venv $TOOLS/py && $TOOLS/py/bin/pip install radon vulture
#            (cd $TOOLS && npm init -y && npm i jscpd knip madge cloc)
set -euo pipefail
NAME=${1:?baseline or after}
ROOT=$(git -C "$(dirname "$0")" rev-parse --show-toplevel)
HERE=$(cd "$(dirname "$0")" && pwd)
OUT=$HERE/$NAME
TOOLS=${TOOLS:?set TOOLS to the tool folder}
BIN=$TOOLS/node_modules/.bin
PY=$TOOLS/py/bin
mkdir -p "$OUT"
cd "$ROOT"

# Own, hand-written code only: generated, vendored and data files are excluded (listed in SCOPE.md).
BE_SRC=backend/src
BE_EXCL="migrations/*,frontend/*,email_delivery/compiled/*,data/*"
FE=frontend/coresync
FE_SRC=$FE/src

{
  echo "commit $(git rev-parse --short HEAD) · $(date -u +%Y-%m-%dT%H:%MZ)"
  echo "radon $($PY/radon --version) · vulture $($PY/vulture --version | cut -d' ' -f2)"
  echo "cloc $($BIN/cloc --version) · jscpd $($BIN/jscpd --version | sed "s/^jscpd //") · knip $($BIN/knip --version) · madge $($BIN/madge --version)"
  echo "node $(node --version) · python $(backend/.venv/bin/python --version | cut -d' ' -f2)"
} > "$OUT/VERSIONS.txt"

# 1. LOC per area
loc() { $BIN/cloc --quiet --csv --exclude-dir=compiled,snapshots,contract,.build,.build-visual,.report,.report-visual,.results,.results-visual,results,.ruff_cache,node_modules,__pycache__,data,migrations,vendor \
          --not-match-f='schema\.d\.ts$|package-lock\.json$' "$@" | tail -n +2; }
{
  echo "area,files,blank,comment,code"
  for a in "backend-src:$BE_SRC" "backend-test:backend/test" "frontend-src:$FE_SRC --exclude-dir=__tests__,test-utils" \
           "frontend-test:$FE_SRC/__tests__ $FE_SRC/test-utils" "frontend-e2e:$FE/e2e" "scripts:scripts $FE/scripts" ; do
    name=${a%%:*}; paths=${a#*:}
    # shellcheck disable=SC2086
    loc $paths | awk -F, -v n="$name" '$2!="SUM"&&$2!="language"{f+=$1;b+=$3;c+=$4;k+=$5} END{print n","f","b","c","k}'
  done
} > "$OUT/loc.csv"

# 2. Complexity
$PY/radon cc -s -j "$BE_SRC" -e "$BE_EXCL" > "$OUT/radon-cc.json"
$PY/radon mi -s -j "$BE_SRC" -e "$BE_EXCL" > "$OUT/radon-mi.json"
(cd "$FE" && npx eslint --no-inline-config --rule '{"complexity":["warn",0]}' -f json --ext .js \
   --ignore-pattern 'src/__tests__/**' --ignore-pattern 'src/test-utils/**' src > "$OUT/eslint-complexity.json" || true)

# 3. Churn (commits touching each file, whole history)
git log --format= --name-only -- "$BE_SRC" "$FE_SRC" | grep -v '^$' | sort | uniq -c | sort -rn > "$OUT/churn.txt"

# 4. Duplication
$BIN/jscpd --silent --min-tokens 60 --reporters json --output "$OUT/jscpd-backend" \
  --ignore "**/migrations/**,**/compiled/**,**/data/**,**/frontend/**,**/__pycache__/**" "$BE_SRC" >/dev/null || true
$BIN/jscpd --silent --min-tokens 60 --reporters json --output "$OUT/jscpd-backend-tests" backend/test \
  --ignore "**/snapshots/**,**/contract/**,**/__pycache__/**" >/dev/null || true
$BIN/jscpd --silent --min-tokens 60 --reporters json --output "$OUT/jscpd-frontend" --format javascript,css \
  --ignore "**/__tests__/**,**/test-utils/**,**/schema.d.ts,**/locales/**" "$FE_SRC" >/dev/null || true
$BIN/jscpd --silent --min-tokens 60 --reporters json --output "$OUT/jscpd-frontend-tests" "$FE_SRC/__tests__" >/dev/null || true

# 5. Dead-code candidates (candidates only: every one is checked by hand in CS-04)
(cd "$BE_SRC" && $PY/vulture . --min-confidence 60 --exclude "migrations,compiled,frontend,__pycache__" > "$OUT/vulture.txt" || true)
(cd "$FE" && $BIN/knip --no-progress --reporter json > "$OUT/knip.json" 2> "$OUT/knip.stderr" || true)

# 6. Import graphs: cycles, fan-in/out
$BIN/madge --circular --json --extensions js "$FE_SRC" --exclude '__tests__|test-utils' > "$OUT/madge-circular.json" 2>/dev/null || true
$BIN/madge --json --extensions js "$FE_SRC" --exclude '__tests__|test-utils' > "$OUT/madge-graph.json" 2>/dev/null || true
backend/.venv/bin/python "$HERE/pyimports.py" "$BE_SRC" > "$OUT/py-imports.json"

# 7. Build size and suite runtimes (the frontend build prints the budget line; timings are wall clock)
(cd "$FE" && npm run -s build 2>&1 | grep -E "^CSS .*initial JS" > "$OUT/build-budget.txt" || true)
(cd "$FE/build" && find . -name '*.js' -o -name '*.css' | while read -r f; do printf '%s\t%s\t%s\n' "$(wc -c < "$f" | tr -d ' ')" "$(gzip -9c "$f" | wc -c | tr -d ' ')" "$f"; done | sort -rn > "$OUT/build-files.tsv")
wall() { local t0 t1; t0=$(python3 -c 'import time;print(time.time())'); "$@"; t1=$(python3 -c 'import time;print(time.time())'); python3 -c "print(round($t1-$t0,1))"; }
if [ "${SKIP_SUITES:-}" != 1 ]; then
  wall sh -c 'backend/.venv/bin/python -m pytest -q -p no:cacheprovider --rootdir backend backend/test 2>&1 | tail -1 > "$0"' "$OUT/pytest-tail.txt" > "$OUT/time-backend.txt"
  (cd "$FE" && wall sh -c 'npx vitest run 2>&1 | grep -E "Test Files|Tests " > "$0"' "$OUT/vitest-tail.txt" > "$OUT/time-frontend.txt")
fi
(cd backend && wall .venv/bin/python -c "import sys; sys.path.insert(0, 'src'); import app_factory" > "$OUT/time-import.txt" || true)

# 8. Summary
python3 "$HERE/summarize.py" "$OUT" > "$OUT/SUMMARY.md"
echo "wrote $OUT/SUMMARY.md"
