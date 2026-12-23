"""Fail on breaking API changes that the changelog doesn't acknowledge (I-15.03).

`make api-diff` dumps the current public spec, runs oasdiff (Docker) against the committed snapshot
backend/api-contract/openapi.snapshot.json and passes its JSON report here:

    python -m scripts.api_diff <oasdiff-breaking.json> <backend/api-contract/CHANGELOG.md>

Every ERR-level change (removed endpoint, removed response field, new required request field, narrower type, ...)
needs a line in the changelog's "## Unreleased" section:

    - BREAKING: <change id> <METHOD> <path> — why, and what clients should do

e.g. `- BREAKING: response-property-removed GET /api/v1/users/{user_id}/values — …`. WARN-level changes are listed
but don't fail. After a release, `make api-snapshot` makes the current spec the new baseline.
"""
import json
import re
import sys

ERR = 3
LINE = re.compile(r"^\s*-\s*BREAKING:\s*(\S+)\s+([A-Z]+)\s+(\S+)")


def acknowledged(changelog):
    section, found = None, set()
    for line in changelog.splitlines():
        if line.startswith("## "):
            section = line[3:].strip().lower()
            continue
        match = LINE.match(line)
        if section == "unreleased" and match:
            found.add(match.groups())
    return found


def check(changes, changelog):
    """(unacknowledged ERR changes, WARN changes)."""
    acked = acknowledged(changelog)
    errors, warnings = [], []
    for change in changes:
        key = (change.get("id"), (change.get("operation") or "").upper(), change.get("path"))
        if change.get("level", 0) >= ERR:
            if key not in acked:
                errors.append(change)
        else:
            warnings.append(change)
    return errors, warnings


def _fmt(change):
    return f"{change.get('id')} {change.get('operation')} {change.get('path')}: {change.get('text')}"


def main(argv):
    if len(argv) != 3:
        print(__doc__, file=sys.stderr)
        return 2
    with open(argv[1], encoding="utf-8") as fh:
        raw = fh.read().strip()
    changes = json.loads(raw) if raw else []
    with open(argv[2], encoding="utf-8") as fh:
        errors, warnings = check(changes, fh.read())
    for change in warnings:
        print(f"warning: {_fmt(change)}")
    if errors:
        print(f"\n✘ {len(errors)} breaking API change(s) without a changelog entry:", file=sys.stderr)
        for change in errors:
            print(f"  - BREAKING: {change.get('id')} {change.get('operation')} {change.get('path')} — {change.get('text')}",
                  file=sys.stderr)
        print("\nKeep the old behaviour (add, don't change), or acknowledge each line above under "
              "'## Unreleased' in backend/api-contract/CHANGELOG.md.", file=sys.stderr)
        return 1
    print(f"✔ no unacknowledged breaking API changes ({len(changes)} change(s) checked)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
