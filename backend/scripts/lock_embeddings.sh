#!/bin/sh
# Compile requirements-embeddings.lock for the worker image (I-03.18). Run inside python:3.13-slim with backend/
# mounted at the working directory (`make lock-embeddings`): torch's CPU wheels are Linux-only. Shared packages are
# constrained to requirements.lock (hashes stripped) so the worker runs the same versions as the API.
set -eu
pip install -q "pip<25.1" pip-tools==7.4.1
grep -E '^[A-Za-z0-9_.-]+==' requirements.lock | sed 's/ *\\$//' > /tmp/constraints.txt
pip-compile -q --generate-hashes --strip-extras --allow-unsafe --no-header -c /tmp/constraints.txt \
  -o requirements-embeddings.lock requirements-embeddings.txt
