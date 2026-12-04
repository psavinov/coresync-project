"""Purge of profile fields the app no longer collects (I-05.21, docs/privacy/retired-fields.md).

`gender` and `age_range` on `users` aren't asked for, accepted or shown any more. Values stored before that stay
until the owner has told users (privacy policy changelog + in-app notice) and the notice period has passed; then:

    backend/.venv/bin/python backend/scripts/purge_retired_fields.py            # dry run: counts only
    backend/.venv/bin/python backend/scripts/purge_retired_fields.py --confirm  # removes the fields

`location` (free text) is retired by I-05.19 and purged the same way once the city picker has replaced it.
"""
import argparse
import sys

RETIRED_USER_FIELDS = ("gender", "age_range")


def purge(db, fields=RETIRED_USER_FIELDS, confirm=False):
    query = {"$or": [{field: {"$exists": True}} for field in fields]}
    matched = db.users.count_documents(query)
    if not confirm:
        return {"users": matched, "purged": 0}
    result = db.users.update_many(query, {"$unset": {field: "" for field in fields}})
    return {"users": matched, "purged": result.modified_count}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Remove profile fields the app no longer collects (I-05.21).")
    parser.add_argument("--confirm", action="store_true", help="really remove them (default: count only)")
    parser.add_argument("--field", action="append", choices=RETIRED_USER_FIELDS + ("location",),
                        help="limit to these fields (default: gender and age_range)")
    args = parser.parse_args(argv)
    from app_factory import create_app
    from db.connection import get_db
    with create_app().app_context():
        result = purge(get_db(), tuple(args.field or RETIRED_USER_FIELDS), confirm=args.confirm)
    print(("purged" if args.confirm else "dry run") + f": {result['users']} user(s) with retired fields, "
          f"{result['purged']} changed")
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
