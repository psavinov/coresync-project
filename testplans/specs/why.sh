#!/bin/bash
# why.sh <pattern> [snapshot-grep]: error + relevant aria snapshot lines for failed tests
for d in .results/*$1*; do
  [ -f "$d/error-context.md" ] || continue
  echo "=================== ${d#.results/}"
  awk '/^# Error details/,/^# Page snapshot/' "$d/error-context.md" | grep -v '^\s*$\|^```\|Call log\|waiting for\|Expect "' | sed -n 2,9p | cut -c1-220
  if [ -n "$2" ]; then awk '/^# Page snapshot/,/^# Test source/' "$d/error-context.md" | grep -iE -B2 -A8 "$2" | head -40 | cut -c1-200; fi
done
