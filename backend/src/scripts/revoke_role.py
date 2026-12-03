"""`python -m scripts.revoke_role --email … --role … --note …` (run from backend/src): revoke a role (I-07.11).

Refuses to revoke the last active admin unless `--force-break-glass` is given; that is audited as
`role.revoke.break_glass` and logged as a security warning.
"""
import argparse
import logging
import sys

from rbac.assignments import LastAdmin, RbacError, revoke
from scripts._cli import cli_actor, find_user, log


def main(argv=None, db=None, out=print, err=None):
    err = err or (lambda line: print(line, file=sys.stderr))
    parser = argparse.ArgumentParser(prog="python -m scripts.revoke_role", description=__doc__.splitlines()[0])
    parser.add_argument("--email", required=True)
    parser.add_argument("--role", required=True)
    parser.add_argument("--note", required=True, help="why (stored in the audit log)")
    parser.add_argument("--force-break-glass", action="store_true",
                        help="allow revoking the last active admin (audited)")
    args = parser.parse_args(argv)
    if db is None:
        from scripts._db import connect
        db = connect()

    user = find_user(db, args.email)
    if user is None:
        err("No account with that email.")
        return 1
    actor = cli_actor()
    try:
        status = revoke(db, user["_id"], args.role, revoked_by=actor, note=args.note, force=args.force_break_glass)
    except LastAdmin:
        err("This is the last active admin. Grant admin to someone else first, or pass --force-break-glass.")
        return 1
    except RbacError as exc:
        err(str(exc))
        return 1
    if status == "not_assigned":
        out(f"User {user['_id']} doesn't hold {args.role}; nothing changed.")
        return 0
    if args.force_break_glass and args.role == "admin":
        log.warning("security role_revoke_break_glass", extra={"event": "role_revoke_break_glass",
                                                               "details": {"actor": actor, "role": args.role}})
    out(f"Revoked {args.role} from user {user['_id']}.")
    return 0


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    sys.exit(main())
