#!/bin/bash
# Run the test-plan specs: ./run.sh [playwright args], e.g. ./run.sh tests/15-community.spec.mjs -g "COM-006"
# Needs the E2E stack (make e2e-up or the coresync-e2e compose project) and frontend/coresync/node_modules.
set -e
cd "$(dirname "$0")"
[ -e node_modules ] || ln -s ../../frontend/coresync/node_modules node_modules
exec npx playwright test -c playwright.config.mjs "$@"
