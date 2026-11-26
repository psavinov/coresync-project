#!/usr/bin/env python
"""Import content/suggestions into MongoDB (I-03.03). Same as `cd backend/src && python -m suggestions.importer`.

    backend/.venv/bin/python backend/scripts/import_suggestions.py [--dry-run] [--draft]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from suggestions.importer import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
