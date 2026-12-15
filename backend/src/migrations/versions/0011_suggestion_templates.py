"""Suggestion templates (I-03.04): indexes, then seed `value_templates` (and any goals/actions) from
content/suggestions via the I-03.03 importer.

The seed runs as a draft import (EN is enough) because RU/ES are still being translated; later deploys run
`python -m suggestions.importer` to publish updates. Set SUGGESTIONS_SEED=0 to skip the seed (the test suite
does, so each test starts with an empty catalogue). Re-running is harmless: the import is idempotent.
"""
import logging
import os

from db.indexes import SUGGESTION_INDEXES, create_indexes, drop_index

log = logging.getLogger(__name__)


def up(db):
    create_indexes(db, SUGGESTION_INDEXES)
    if os.environ.get("SUGGESTIONS_SEED", "1") == "0":
        return
    from suggestions.importer import run_import
    result = run_import(db, required_languages=("en",))
    if not result["ok"]:
        raise RuntimeError("suggestions content is invalid: " + "; ".join(result["errors"][:5]))
    log.info("seeded suggestion templates: %s", result["summary"])


def down(db):
    # Templates are content, not schema: keep them (user values link to their ids). Only drop the indexes.
    for collection, _, options in SUGGESTION_INDEXES:
        drop_index(db[collection], options["name"])
