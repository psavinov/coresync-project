"""Backfill `values.template_key` (I-03.05): link each user value to the value template whose title matches it in
any language (case-insensitive, trimmed). Matched values become catalogue values (`custom: false`); unmatched ones
are left as they are. Only values without a `template_key` are touched, so re-running changes nothing.
"""
import logging

from migrations.runner import batched

log = logging.getLogger(__name__)


def _norm(text):
    return " ".join(str(text or "").split()).casefold()


def up(db):
    by_title = {}
    for template in db.value_templates.find({}, {"i18n": 1}):
        for texts in (template.get("i18n") or {}).values():
            by_title.setdefault(_norm(texts.get("title")), template["_id"])
    matched = unmatched = 0
    query = {"$or": [{"template_key": {"$exists": False}}, {"template_key": None}]}
    for chunk in batched(db.values, query, 500, {"title": 1}):
        for value in chunk:
            key = by_title.get(_norm(value.get("title")))
            if key:
                db.values.update_one({"_id": value["_id"]}, {"$set": {"template_key": key, "custom": False}})
                matched += 1
            else:
                unmatched += 1
    log.info("values.template_key backfill: %d matched, %d left as custom", matched, unmatched)
    return {"matched": matched, "unmatched": unmatched}


def down(db):
    db.values.update_many({}, {"$unset": {"template_key": ""}})
