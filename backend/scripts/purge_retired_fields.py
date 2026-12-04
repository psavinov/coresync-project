#!/usr/bin/env python
"""Remove profile fields the app no longer collects (I-05.21). Run only after the notice period
(docs/privacy/retired-fields.md).

    backend/.venv/bin/python backend/scripts/purge_retired_fields.py [--confirm] [--field gender ...]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from util.retired_fields import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
