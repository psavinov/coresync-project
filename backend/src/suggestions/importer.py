"""Validated, idempotent import of the suggestions content (I-03.03, plans/03 §3.4 step 4).

    cd backend/src && python -m suggestions.importer [--dry-run] [--draft] [--content DIR]
    (or backend/scripts/import_suggestions.py)

* Invalid content never reaches the database: any validation error aborts before the first write.
* Upserts by `_id`. A template whose content changed gets `version + 1` and a new `updated_at`; unchanged ones are
  left alone, so a second run reports 0 changes.
* Ids that disappeared from the content are deactivated (`active: false`, version bumped), never deleted, so
  user links (`template_key`) stay valid. A template that comes back is reactivated.
* `popularity` belongs to the ranking job (I-03.10): new templates start at 0 and the import never overwrites it.
* `--draft` accepts EN-only content (for local work); publishing requires en, ru and es.
"""
import argparse
import json
import sys

from suggestions.content import CONTENT_DIR, load_tree
from suggestions.models import LANGUAGES, validate_catalogue
from util.time_util import utcnow

COLLECTIONS = {"values": "value_templates", "goals": "goal_templates", "actions": "action_templates"}
MANAGED = {"_id", "version", "updated_at", "popularity", "acceptance", "active",   # popularity job: I-03.10
           "embedding"}                                                          # embeddings job: I-03.18


def _content(template):
    doc = template.model_dump(mode="json", exclude={"popularity", "version"})
    doc["_id"] = doc.pop("id")
    return doc


def plan_changes(db, catalogue):
    """{kind: {"create": [docs], "update": [docs], "deactivate": [ids], "unchanged": n}} without writing."""
    plan = {}
    for kind, collection in COLLECTIONS.items():
        existing = {d["_id"]: d for d in db[collection].find()}
        entry = {"create": [], "update": [], "deactivate": [], "unchanged": 0}
        wanted = set()
        for order, template in enumerate(getattr(catalogue, kind)):
            doc = _content(template)
            doc["order"] = order   # editorial order: position in the content tree, the last ranking tie-break
            wanted.add(doc["_id"])
            current = existing.get(doc["_id"])
            if current is None:
                entry["create"].append(doc)
            elif {k: v for k, v in current.items() if k not in MANAGED} != {k: v for k, v in doc.items() if k not in MANAGED} \
                    or current.get("active") is not doc["active"]:
                entry["update"].append(doc)
            else:
                entry["unchanged"] += 1
        entry["deactivate"] = sorted(i for i, d in existing.items() if i not in wanted and d.get("active", True))
        plan[kind] = entry
    return plan


def summary(plan):
    return {kind: {"created": len(p["create"]), "updated": len(p["update"]), "deactivated": len(p["deactivate"]),
                   "unchanged": p["unchanged"]} for kind, p in plan.items()}


def total_changes(plan):
    return sum(len(p["create"]) + len(p["update"]) + len(p["deactivate"]) for p in plan.values())


def apply_changes(db, plan, now=None):
    now = now or utcnow()
    for kind, collection in COLLECTIONS.items():
        entry = plan[kind]
        for doc in entry["create"]:
            db[collection].insert_one({**doc, "version": 1, "popularity": 0, "updated_at": now})
        for doc in entry["update"]:
            fields = {k: v for k, v in doc.items() if k != "_id"}
            db[collection].update_one({"_id": doc["_id"]}, {"$set": {**fields, "updated_at": now}, "$inc": {"version": 1}})
        if entry["deactivate"]:
            db[collection].update_many({"_id": {"$in": entry["deactivate"]}},
                                       {"$set": {"active": False, "updated_at": now}, "$inc": {"version": 1}})


def run_import(db, raw=None, *, dry_run=False, required_languages=LANGUAGES):
    """Returns {"ok", "errors", "changes", "summary"}. Nothing is written when there are errors or on dry run."""
    raw = raw if raw is not None else load_tree()
    if not raw.get("values"):
        # An empty tree would deactivate every template: refuse instead (wrong path, content not mounted, …).
        return {"ok": False, "errors": ["no value templates found; check SUGGESTIONS_CONTENT_DIR"], "changes": 0, "summary": {}}
    catalogue, errors = validate_catalogue(raw, required_languages=required_languages)
    if errors:
        return {"ok": False, "errors": errors, "changes": 0, "summary": {}}
    plan = plan_changes(db, catalogue)
    if not dry_run:
        apply_changes(db, plan)
    return {"ok": True, "errors": [], "changes": total_changes(plan), "summary": summary(plan)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--dry-run", action="store_true", help="validate and report the diff, write nothing")
    parser.add_argument("--draft", action="store_true", help="accept EN-only content (local work, not for deploys)")
    parser.add_argument("--content", default=str(CONTENT_DIR), help="content directory")
    args = parser.parse_args(argv)

    from app_factory import create_app
    from db.connection import get_db
    with create_app().app_context():
        result = run_import(get_db(), load_tree(args.content), dry_run=args.dry_run,
                            required_languages=("en",) if args.draft else LANGUAGES)
    if not result["ok"]:
        print(f"Import refused, {len(result['errors'])} problem(s):", file=sys.stderr)
        for error in result["errors"]:
            print(f"  - {error}", file=sys.stderr)
        return 1
    mode = "dry run" if args.dry_run else "imported"
    print(f"{mode}: {result['changes']} change(s)\n{json.dumps(result['summary'], indent=2)}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
