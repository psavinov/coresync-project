#!/usr/bin/env python3
"""Grafana teams, members and folder permissions (OB-19), applied through the HTTP API.

Grafana OSS can't provision permissions from files (that's Enterprise), so this script does it, idempotently: run it
after every deploy that changes the access file or the folder tree. Standard library only, so it runs from the API
image on the internal network (docs/observability/grafana.md):

    python3 bootstrap.py role-path ACCESS.json        # JMESPath for GRAFANA_ROLE_ATTRIBUTE_PATH (who may sign in, role)
    python3 bootstrap.py apply ACCESS.json --url http://grafana:3000 --host grafana.example.com \
        --password-file /run/secrets/grafana_admin_password
    python3 bootstrap.py apply ACCESS.json … --dry-run  # print what would change

ACCESS.json (personal data: keep it next to the secrets, never in git; example: access.example.json):

    {"admins": ["owner@example.com"],
     "teams": {"Ops": ["a@example.com"], "Security": ["b@example.com"], "Product": ["c@example.com"]}}

Roles: admins → Admin (the owner); Ops and Security → Editor (they need Explore during incidents); Product → Viewer.
Nobody else gets a role, and with `role_attribute_strict` Grafana refuses their sign-in. Folder access follows
plans/…/Observability/Dashboards.md: everybody → 00, Ops → 10/20/90, Security → 30/90, Product → 40. A team member
who hasn't signed in yet has no Grafana user: they are listed as pending; run `apply` again after their first login.
"""
import argparse
import base64
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

TEAMS = ("Ops", "Security", "Product")
ROLE_OF_TEAM = {"Ops": "Editor", "Security": "Editor", "Product": "Viewer"}
EVERYONE = "everyone"
# Folder prefix (the dashboards/<NN-name> directory, which is the folder title) → who may view it.
FOLDER_ACCESS = {
    "00": (EVERYONE,),
    "10": ("Ops",),
    "20": ("Ops",),
    "30": ("Security",),
    "40": ("Product",),
    "90": ("Ops", "Security"),
}
VIEW = 1


def load_access(path):
    with open(path, encoding="utf-8") as handle:
        data = json.load(handle)
    admins = [e.strip().lower() for e in data.get("admins", [])]
    teams = {team: [e.strip().lower() for e in data.get("teams", {}).get(team, [])] for team in TEAMS}
    unknown = set(data.get("teams", {})) - set(TEAMS)
    if unknown:
        raise ValueError(f"unknown teams {sorted(unknown)}; allowed: {', '.join(TEAMS)}")
    if not admins:
        raise ValueError("at least one admin (the owner) is required")
    for email in admins + [e for members in teams.values() for e in members]:
        if "@" not in email or "'" in email or "\\" in email:
            raise ValueError(f"not an e-mail address: {email!r}")
    return {"admins": admins, "teams": teams}


def roles(access):
    """e-mail → Grafana role, the highest one when someone is in several teams."""
    rank = {"Viewer": 1, "Editor": 2, "Admin": 3}
    result = {}
    for team, members in access["teams"].items():
        for email in members:
            role = ROLE_OF_TEAM[team]
            if rank[role] > rank.get(result.get(email), 0):
                result[email] = role
    for email in access["admins"]:
        result[email] = "Admin"
    return result


def role_path(access):
    """JMESPath for [auth.google] role_attribute_path; anyone not listed gets no role (refused with strict mode)."""
    by_role = {}
    for email, role in sorted(roles(access).items()):
        by_role.setdefault(role, []).append(email)
    parts = []
    for role in ("Admin", "Editor", "Viewer"):
        if by_role.get(role):
            emails = ", ".join(f"'{e}'" for e in by_role[role])
            parts.append(f"contains([{emails}], email) && '{role}'")
    return " || ".join(parts)


def folder_items(prefix, team_ids):
    """Permission items for one folder: View for the listed teams (or every signed-in role for `everyone`)."""
    items = []
    for who in FOLDER_ACCESS.get(prefix, ()):
        if who == EVERYONE:
            items += [{"role": "Viewer", "permission": VIEW}, {"role": "Editor", "permission": VIEW}]
        else:
            items.append({"teamId": team_ids[who], "permission": VIEW})
    return items


class Grafana:
    def __init__(self, url, user, password, host=None):
        self.url = url.rstrip("/")
        token = base64.b64encode(f"{user}:{password}".encode()).decode()
        self.headers = {"Authorization": f"Basic {token}", "Content-Type": "application/json",
                        "Accept": "application/json"}
        if host:        # enforce_domain: Grafana redirects requests for any other host name
            self.headers["Host"] = host

    def call(self, method, path, body=None, ok_missing=False):
        data = json.dumps(body).encode() if body is not None else None
        request = urllib.request.Request(self.url + path, data=data, method=method, headers=self.headers)
        try:
            with urllib.request.urlopen(request, timeout=15) as response:
                raw = response.read()
        except urllib.error.HTTPError as exc:
            if ok_missing and exc.code == 404:
                return None
            raise SystemExit(f"✘ {method} {path}: HTTP {exc.code} {exc.read()[:300]!r}") from None
        return json.loads(raw) if raw else None


def apply(api, access, dry_run=False, out=print):
    changes, pending = [], []
    team_ids = {}
    for team in TEAMS:
        found = api.call("GET", "/api/teams/search?" + urllib.parse.urlencode({"name": team}))["teams"]
        match = [t for t in found if t["name"] == team]
        if match:
            team_ids[team] = match[0]["id"]
        elif dry_run:
            changes.append(f"create team {team}")
            team_ids[team] = -1
        else:
            team_ids[team] = api.call("POST", "/api/teams", {"name": team})["teamId"]
            changes.append(f"created team {team}")

    for team in TEAMS:
        wanted = set(access["teams"][team])
        current = {}
        if team_ids[team] > 0:
            for member in api.call("GET", f"/api/teams/{team_ids[team]}/members"):
                current[member["email"].lower()] = member["userId"]
        for email in sorted(wanted - set(current)):
            user = api.call("GET", "/api/users/lookup?" + urllib.parse.urlencode({"loginOrEmail": email}), ok_missing=True)
            if user is None:
                pending.append(f"{email} ({team}): no Grafana user yet, sign in once and run apply again")
                continue
            if not dry_run:
                api.call("POST", f"/api/teams/{team_ids[team]}/members", {"userId": user["id"]})
            changes.append(f"add {email} to {team}")
        for email in sorted(set(current) - wanted):
            if not dry_run:
                api.call("DELETE", f"/api/teams/{team_ids[team]}/members/{current[email]}")
            changes.append(f"remove {email} from {team}")

    folders = api.call("GET", "/api/folders?limit=1000")
    seen = set()
    for folder in folders:
        prefix = folder["title"][:2]
        if prefix not in FOLDER_ACCESS:
            continue
        seen.add(prefix)
        wanted = folder_items(prefix, team_ids)
        current = api.call("GET", f"/api/folders/{folder['uid']}/permissions")
        current_set = {(p.get("teamId") or 0, p.get("role") or "", p["permission"]) for p in current
                       if not p.get("userId") and (p.get("teamId") or p.get("role"))}
        wanted_set = {(i.get("teamId") or 0, i.get("role") or "", i["permission"]) for i in wanted}
        if current_set != wanted_set or any(p.get("userId") for p in current):
            if not dry_run:
                api.call("POST", f"/api/folders/{folder['uid']}/permissions", {"items": wanted})
            changes.append(f"set permissions of folder {folder['title']}")
    for prefix in sorted(set(FOLDER_ACCESS) - seen):
        pending.append(f"folder {prefix}-… not found in Grafana (dashboards not provisioned yet?)")

    for line in changes or ["nothing to change"]:
        out(("would " if dry_run and changes else "") + line)
    for line in pending:
        out("pending: " + line)
    return changes, pending


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    sub = parser.add_subparsers(dest="command", required=True)
    rp = sub.add_parser("role-path", help="print GRAFANA_ROLE_ATTRIBUTE_PATH")
    rp.add_argument("access")
    ap = sub.add_parser("apply", help="create teams, set members and folder permissions")
    ap.add_argument("access")
    ap.add_argument("--url", default="http://grafana:3000")
    ap.add_argument("--user", default="admin")
    ap.add_argument("--password-file", default="/run/secrets/grafana_admin_password")
    ap.add_argument("--host", default=os.environ.get("GRAFANA_DOMAIN"), help="public host name (default $GRAFANA_DOMAIN)")
    ap.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    access = load_access(args.access)
    if args.command == "role-path":
        print(role_path(access))
        return 0
    with open(args.password_file, encoding="utf-8") as handle:
        password = handle.read().strip()
    apply(Grafana(args.url, args.user, password, args.host), access, dry_run=args.dry_run)
    return 0


if __name__ == "__main__":
    sys.exit(main())
