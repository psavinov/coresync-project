#!/bin/sh
# Rebuilds the About figure variants in public/img (I-09.14). The hero photos are built by scripts/build-hero.py (DS-16).
set -eu
python3 "$(dirname "$0")/recolor-about.py"   # About figure: transparent, per theme (about-light / about-dark)
