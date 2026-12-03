"""`python -m scripts.grant_role --email … --role admin --note …` (run from backend/src): grant a role (I-07.11).

The only way to create the first admin (plans/07 §7.7): there is no API, environment variable or sign-up path for
it. The account must exist and have a verified email. Idempotent; every grant is audited with the OS user and host.
"""
import argparse
import datetime
import sys

from rbac.assignments import RbacError, grant
from scripts._cli import cli_actor, find_user


def _date(value):
    try:
        parsed = datetime.datetime.fromisoformat(value)
    except ValueError:
        raise argparse.ArgumentTypeError("use an ISO date/time, e.g. 2027-01-31 or 2027-01-31T12:00") from None
    if parsed.tzinfo is not None:
        parsed = parsed.astimezone(datetime.timezone.utc).replace(tzinfo=None)
    return parsed


def main(argv=None, db=None, out=print, err=None):
    err = err or (lambda line: print(line, file=sys.stderr))
    parser = argparse.ArgumentParser(prog="python -m scripts.grant_role", description=__doc__.splitlines()[0])
    parser.add_argument("--email", required=True)
    parser.add_argument("--role", required=True)
    parser.add_argument("--note", required=True, help="why (stored on the assignment and in the audit log)")
    parser.add_argument("--expires", type=_date, help="optional end (UTC), ISO 8601")
    args = parser.parse_args(argv)
    if db is None:
        from scripts._db import connect
        db = connect()

    user = find_user(db, args.email)
    if user is None:
        err("No account with that email. The person must sign up first.")
        return 1
    if not user.get("email_verified"):
        err("That account hasn't verified its email yet; roles can only be granted to verified accounts.")
        return 1
    try:
        doc, status = grant(db, user["_id"], args.role, granted_by=cli_actor(), source="manual",
                            expires_at=args.expires, note=args.note)
    except RbacError as exc:
        err(str(exc))
        return 1
    expiry = f" until {doc['expires_at']:%Y-%m-%d %H:%M} UTC" if doc.get("expires_at") else ""
    messages = {"created": f"Granted {args.role} to user {user['_id']}{expiry}.",
                "updated": f"Updated {args.role} for user {user['_id']}{expiry or ' (no expiry)'}.",
                "unchanged": f"User {user['_id']} already has {args.role}{expiry}; nothing changed."}
    out(messages[status])
    return 0


if __name__ == "__main__":
    sys.exit(main())
