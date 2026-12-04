#!/usr/bin/env python
"""Import GeoNames cities into MongoDB `places` (I-05.15). Same as `cd backend/src && python -m places.importer`.

    backend/.venv/bin/python backend/scripts/import_places.py --cities cities15000.zip \
        [--alternate-names alternateNamesV2.zip] [--dry-run]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from places.importer import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
