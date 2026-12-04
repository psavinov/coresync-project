#!/usr/bin/env python
"""Matching load test (I-06.25): synthetic users, then the nightly matching job, timed. See src/social/load_test.py.

    backend/.venv/bin/python backend/scripts/matching_load_test.py --users 100000 [--profile] [--keep]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from social.load_test import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
